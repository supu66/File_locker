# voice_utils.py
import speech_recognition as sr

def listen_for_phrase(timeout=5) -> str | None:
    """
    Listen to the microphone and return the transcribed text.
    Returns None if nothing is heard or recognition fails.
    """
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        print("🎤 Speak now... (you have {} seconds)".format(timeout))
        try:
            # Adjust for ambient noise
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=5)
            text = recognizer.recognize_google(audio)
            return text.lower().strip()
        except sr.WaitTimeoutError:
            print("⏱️  No speech detected within timeout.")
            return None
        except sr.UnknownValueError:
            print("🤷 Could not understand the audio.")
            return None
        except sr.RequestError:
            print("🌐 Network error (Google API unreachable).")
            return None