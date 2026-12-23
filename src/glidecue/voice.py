"""One short, in-memory microphone recording."""

import io
import wave

from PySide6.QtCore import QBuffer, QIODevice
from PySide6.QtMultimedia import QAudioFormat, QAudioSource, QMediaDevices

from .planner import Problem


class Recorder:
    def __init__(self):
        device = QMediaDevices.defaultAudioInput()
        fmt = QAudioFormat()
        fmt.setChannelCount(1)
        fmt.setSampleFormat(QAudioFormat.SampleFormat.Int16)
        for rate in (16000, 48000, 44100):
            fmt.setSampleRate(rate)
            if device.isFormatSupported(fmt):
                break
        else:
            raise Problem("No supported microphone. Check input permissions.")
        self.rate = rate
        self.buffer = QBuffer()
        self.buffer.open(QIODevice.WriteOnly)
        self.source = QAudioSource(device, fmt)
        self.source.start(self.buffer)

    def finish(self):
        self.source.stop()
        data = bytes(self.buffer.data())[: self.rate * 2 * 15]
        self.buffer.close()
        if len(data) < self.rate // 2:
            raise Problem("No recording available. Check microphone access and retry.")
        out = io.BytesIO()
        with wave.open(out, "wb") as recording:
            recording.setnchannels(1)
            recording.setsampwidth(2)
            recording.setframerate(self.rate)
            recording.writeframes(data)
        return out.getvalue()
