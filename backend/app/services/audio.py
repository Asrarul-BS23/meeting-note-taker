from __future__ import annotations

import logging
import threading
from collections import deque

import numpy as np
import sounddevice as sd
from scipy import signal as scipy_signal

logger = logging.getLogger(__name__)

TARGET_SAMPLE_RATE = 16_000
CHUNK_SECONDS = 1.5
CHUNK_SAMPLES = int(TARGET_SAMPLE_RATE * CHUNK_SECONDS)


def _resample(audio: np.ndarray, orig_sr: int) -> np.ndarray:
    if orig_sr == TARGET_SAMPLE_RATE:
        return audio
    target_len = int(len(audio) * TARGET_SAMPLE_RATE / orig_sr)
    return scipy_signal.resample(audio, target_len).astype(np.float32)


def list_audio_devices() -> list[dict]:
    """Return all available audio devices including WASAPI loopback devices."""
    devices = []

    sd_devices = sd.query_devices()
    for i, dev in enumerate(sd_devices):
        if dev["max_input_channels"] > 0:
            devices.append({
                "index": i,
                "name": dev["name"],
                "max_input_channels": dev["max_input_channels"],
                "default_sample_rate": dev["default_samplerate"],
                "is_loopback": False,
                "source": "sounddevice",
            })

    try:
        import pyaudiowpatch as pyaudio

        p = pyaudio.PyAudio()
        try:
            wasapi_info = p.get_host_api_info_by_type(pyaudio.paWASAPI)
            for i in range(p.get_device_count()):
                dev = p.get_device_info_by_index(i)
                if (
                    dev.get("hostApi") == wasapi_info["index"]
                    and dev.get("isLoopbackDevice", False)
                    and dev.get("maxInputChannels", 0) > 0
                ):
                    devices.append({
                        "index": i,
                        "name": dev["name"],
                        "max_input_channels": dev["maxInputChannels"],
                        "default_sample_rate": dev["defaultSampleRate"],
                        "is_loopback": True,
                        "source": "pyaudiowpatch",
                    })
        finally:
            p.terminate()
    except Exception as exc:
        logger.warning("Could not enumerate WASAPI loopback devices: %s", exc)

    return devices


def _find_default_loopback() -> tuple[int, int] | None:
    try:
        import pyaudiowpatch as pyaudio

        p = pyaudio.PyAudio()
        try:
            wasapi_info = p.get_host_api_info_by_type(pyaudio.paWASAPI)
            for i in range(p.get_device_count()):
                dev = p.get_device_info_by_index(i)
                if (
                    dev.get("hostApi") == wasapi_info["index"]
                    and dev.get("isLoopbackDevice", False)
                    and dev.get("maxInputChannels", 0) > 0
                ):
                    return i, int(dev["defaultSampleRate"])
        finally:
            p.terminate()
    except Exception as exc:
        logger.warning("WASAPI loopback auto-detect failed: %s", exc)
    return None


class AudioCapture:
    """Captures mic (sounddevice) + system audio (pyaudiowpatch WASAPI loopback),
    mixes both at 16kHz, and makes combined chunks available via get_chunk()."""

    def __init__(
        self,
        mic_device_index: int | None = None,
        loopback_device_index: int | None = None,
        mic_gain: float = 1.0,
    ) -> None:
        self._mic_index = mic_device_index
        self._loopback_index = loopback_device_index
        self._mic_gain = mic_gain
        self._lock = threading.Lock()
        self._mic_buf: deque[np.ndarray] = deque()
        self._loopback_buf: deque[np.ndarray] = deque()
        self._mic_sr: int = TARGET_SAMPLE_RATE
        self._loopback_sr: int = TARGET_SAMPLE_RATE
        self._loopback_channels: int = 1
        self._sd_stream: sd.InputStream | None = None
        self._pa_stream = None
        self._pa_instance = None

    def _mic_callback(self, indata: np.ndarray, frames: int, time_info, status) -> None:
        mono = indata[:, 0] if indata.ndim > 1 else indata.flatten()
        resampled = _resample(mono, self._mic_sr)
        if self._mic_gain != 1.0:
            resampled = np.clip(resampled * self._mic_gain, -1.0, 1.0)
        with self._lock:
            self._mic_buf.append(resampled)

    def _loopback_callback(self, in_data: bytes, frame_count: int, time_info, status) -> tuple:
        import pyaudiowpatch as pyaudio

        arr = np.frombuffer(in_data, dtype=np.float32)
        if self._loopback_channels > 1:
            arr = arr.reshape(-1, self._loopback_channels).mean(axis=1)
        resampled = _resample(arr, self._loopback_sr)
        with self._lock:
            self._loopback_buf.append(resampled)
        return (None, pyaudio.paContinue)

    def start(self) -> None:
        self._start_mic()
        self._start_loopback()
        logger.info("Audio capture started (mic + loopback)")

    def stop(self) -> None:
        if self._sd_stream:
            self._sd_stream.stop()
            self._sd_stream.close()
            self._sd_stream = None
        if self._pa_stream:
            self._pa_stream.stop_stream()
            self._pa_stream.close()
            self._pa_stream = None
        if self._pa_instance:
            self._pa_instance.terminate()
            self._pa_instance = None
        logger.info("Audio capture stopped")

    def _start_mic(self) -> None:
        dev_idx = self._mic_index if self._mic_index is not None else sd.default.device[0]
        dev = sd.query_devices(dev_idx)
        self._mic_sr = int(dev["default_samplerate"])
        logger.info(
            "Mic opened: [%s] %s  sr=%d  gain=%.1f",
            dev_idx, dev["name"], self._mic_sr, self._mic_gain,
        )
        self._sd_stream = sd.InputStream(
            device=dev_idx,
            channels=1,
            samplerate=self._mic_sr,
            dtype="float32",
            callback=self._mic_callback,
        )
        self._sd_stream.start()

    def _start_loopback(self) -> None:
        try:
            import pyaudiowpatch as pyaudio
        except ImportError:
            logger.warning("pyaudiowpatch not available — loopback capture disabled")
            return

        loopback_info = _find_default_loopback() if self._loopback_index is None else None

        if self._loopback_index is not None:
            p_tmp = pyaudio.PyAudio()
            dev = p_tmp.get_device_info_by_index(self._loopback_index)
            p_tmp.terminate()
            loopback_idx = self._loopback_index
            self._loopback_sr = int(dev["defaultSampleRate"])
            self._loopback_channels = int(dev["maxInputChannels"])
        elif loopback_info:
            loopback_idx, self._loopback_sr = loopback_info
            p_tmp = pyaudio.PyAudio()
            dev = p_tmp.get_device_info_by_index(loopback_idx)
            self._loopback_channels = int(dev["maxInputChannels"])
            p_tmp.terminate()
        else:
            logger.warning("No WASAPI loopback device found — remote audio will not be captured")
            return

        self._pa_instance = pyaudio.PyAudio()
        self._pa_stream = self._pa_instance.open(
            format=pyaudio.paFloat32,
            channels=self._loopback_channels,
            rate=self._loopback_sr,
            input=True,
            input_device_index=loopback_idx,
            frames_per_buffer=1024,
            stream_callback=self._loopback_callback,
        )
        self._pa_stream.start_stream()
        logger.info(
            "Loopback opened: [%d] %s  sr=%d  ch=%d",
            loopback_idx, dev["name"], self._loopback_sr, self._loopback_channels,
        )

    def get_mic_chunk(self) -> np.ndarray | None:
        with self._lock:
            if sum(len(f) for f in self._mic_buf) < CHUNK_SAMPLES:
                return None
            audio = self._drain(self._mic_buf, CHUNK_SAMPLES)
            logger.debug("Mic RMS=%.4f", float(np.sqrt(np.mean(audio ** 2))))
            return audio

    def get_loopback_chunk(self) -> np.ndarray | None:
        with self._lock:
            if sum(len(f) for f in self._loopback_buf) < CHUNK_SAMPLES:
                return None
            audio = self._drain(self._loopback_buf, CHUNK_SAMPLES)
            logger.debug("Loopback RMS=%.4f", float(np.sqrt(np.mean(audio ** 2))))
            return audio

    @staticmethod
    def _drain(buf: deque[np.ndarray], n_samples: int) -> np.ndarray:
        collected: list[np.ndarray] = []
        collected_len = 0
        while buf and collected_len < n_samples:
            frame = buf.popleft()
            needed = n_samples - collected_len
            if len(frame) <= needed:
                collected.append(frame)
                collected_len += len(frame)
            else:
                collected.append(frame[:needed])
                buf.appendleft(frame[needed:])
                collected_len += needed
        result = np.concatenate(collected) if collected else np.zeros(n_samples, dtype=np.float32)
        return result[:n_samples].astype(np.float32)
