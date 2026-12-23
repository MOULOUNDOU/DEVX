"""Messages vocaux sans accès au micro ni à Groq."""

import wave
from io import BytesIO
from unittest.mock import Mock

import httpx
import pytest
from streamlit.testing.v1 import AppTest

from agent import voice
from config.ai import TRANSCRIPTIONS_URL


def recording(sample=b"\x01\x05"):
    buf = BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setparams((1, 2, 16000, 0, "NONE", ""))
        wav.writeframes(sample * 16000)
    return buf.getvalue()


def test_whisper_request(monkeypatch):
    audio = recording()
    post = Mock(
        return_value=httpx.Response(
            200,
            request=httpx.Request("POST", TRANSCRIPTIONS_URL),
            json={"text": "  Créer une bibliothèque.  "},
        )
    )
    monkeypatch.setattr(httpx, "post", post)
    assert voice.transcribe(audio, api_key="gsk_test") == "Créer une bibliothèque."
    post.assert_called_once()
    args, kwargs = post.call_args
    assert args == ("https://api.groq.com/openai/v1/audio/transcriptions",)
    assert kwargs["data"]["model"] == "whisper-large-v3-turbo"
    assert kwargs["files"] == {"file": ("message.wav", audio, "audio/wav")}
    assert kwargs["headers"]["Authorization"] == "Bearer gsk_test"
    assert not kwargs["follow_redirects"]


@pytest.mark.parametrize(
    "status,body,reason",
    [
        (429, {}, "Limite"),
        (401, {"error": "secret"}, "indisponible"),
        (200, {"text": "  "}, "Aucune parole"),
        (200, {"text": 2}, "indisponible"),
    ],
)
def test_voice_failure(monkeypatch, caplog, status, body, reason):
    response = httpx.Response(
        status, request=httpx.Request("POST", TRANSCRIPTIONS_URL), json=body
    )
    monkeypatch.setattr(httpx, "post", Mock(return_value=response))
    with pytest.raises(voice.VoiceError, match=reason) as error:
        voice.transcribe(recording(), api_key="gsk_secret")
    assert "secret" not in str(error.value) + caplog.text


def test_invalid_recordings_never_leave_server(monkeypatch):
    post = Mock()
    monkeypatch.setattr(httpx, "post", post)
    for audio in (b"", b"bad", recording(b"\x00\x00")):
        with pytest.raises(voice.VoiceError):
            voice.transcribe(audio, api_key="gsk_test")
    monkeypatch.setattr(voice, "MAX_AUDIO_MB", 0)
    with pytest.raises(voice.VoiceError, match="25 Mo"):
        voice.transcribe(recording(), api_key="gsk_test")
    post.assert_not_called()


def chat():
    import streamlit as st

    from components.chat import composer
    from services.project_service import Settings

    result = composer(
        key="message",
        placeholder="Votre message",
        voice=Settings(key="gsk_test", offline=st.session_state.get("offline", False)),
    )
    if result:
        st.session_state.setdefault("sent", []).append(result)


def test_chat_with_and_without_voice():
    app = AppTest.from_function(chat).run()
    assert app.chat_input[0].proto.accept_audio
    app.chat_input[0].set_value("Texte seul").run()
    app.session_state["offline"] = True
    app.run()
    assert not app.chat_input[0].proto.accept_audio
    app.chat_input[0].set_value("Local").run()
    assert not app.exception and app.session_state["sent"] == ["Texte seul", "Local"]


@pytest.mark.parametrize("draft", ["", "Projet scolaire"])
def test_audio_submission(monkeypatch, draft):
    import streamlit as st

    from components import chat as ui

    # AppTest sait envoyer le texte, mais ne simule pas le micro du navigateur.
    original = st.chat_input
    audio = recording()
    submission = Mock(text=draft, audio=BytesIO(audio))
    responses = iter([submission, None])

    def microphone(*args, **kwargs):
        original(*args, **kwargs)
        return next(responses)

    monkeypatch.setattr(st, "chat_input", microphone)
    transcribe = Mock(return_value="Suivre les cours.")
    monkeypatch.setattr(ui, "transcribe", transcribe)
    app = AppTest.from_function(chat).run()
    app.run()
    assert not app.exception
    assert app.session_state["sent"] == [(draft + "\nSuivre les cours.").strip()]
    transcribe.assert_called_once_with(audio, api_key="gsk_test")
