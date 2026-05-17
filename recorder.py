import sounddevice as sd
import numpy as np
import wave

class AudioRecorder:
    def __init__(self, sample_rate=16000):
        self.sample_rate = sample_rate
        self.recording = []
        self.stream = None

    def _callback(self, indata, frames, time, status):
        """Wird kontinuierlich vom Mikrofon aufgerufen"""
        if status:
            print(status, flush=True)
        self.recording.append(indata.copy())

    def start(self):
        """Startet die Aufnahme im Hintergrund"""
        self.recording = []
        self.stream = sd.InputStream(
            samplerate=self.sample_rate,
            channels=1,
            dtype='int16',
            callback=self._callback
        )
        self.stream.start()
        print("Aufnahme gestartet...")

    def stop_and_save(self, filename):
        """Stoppt die Aufnahme und speichert die WAV-Datei ohne scipy"""
        if self.stream:
            self.stream.stop()
            self.stream.close()
            self.stream = None
            
        if not self.recording:
            return None

        # Kombiniere alle aufgenommenen Chunks
        audio_data = np.concatenate(self.recording, axis=0)

        # Nutze Pythons eingebautes wave-Modul (braucht kein scipy!)
        with wave.open(filename, 'wb') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)  # 16-bit entspricht 2 Bytes
            wf.setframerate(self.sample_rate)
            wf.writeframes(audio_data.tobytes())

        print(f"Datei gespeichert: {filename}")
        return filename