"""Copie locale sans réexécuter le dialogue ni envoyer le contenu à un tiers."""

import streamlit as st

from components.icons import ICON_PATHS

_COPY = st.components.v2.component(
    "devx_copy_reply",
    html=f"""
    <button type="button" title="Copier la réponse" aria-label="Copier la réponse">
      <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor"
           stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"
           aria-hidden="true">{ICON_PATHS["copy"]}</svg>
      <span>Copier</span>
    </button>
    <span role="status"></span>
    """,
    css="""
    :host {display:block}
    button {display:inline-flex;align-items:center;gap:6px;background:transparent;
      color:#536982;font:500 12px/1.4 'Segoe UI',sans-serif;padding:5px 7px;
      border:0;border-radius:8px;cursor:pointer;min-height:31px}
    button:hover,button:focus-visible {background:#eef4fb;color:#144f9b}
    button:focus-visible {outline:2px solid #165cc0;outline-offset:-2px}
    button.done {color:#0b7052}
    [role=status] {font:12px 'Segoe UI',sans-serif;color:#8a4200}
    """,
    js="""
    export default function ({parentElement, data}) {
      const button = parentElement.querySelector("button");
      const label = button.querySelector("span");
      const status = parentElement.querySelector("[role=status]");
      button.onclick = async () => {
        clearTimeout(button.timer);
        try {
          await navigator.clipboard.writeText(data.text);
          button.classList.add("done");
          label.textContent = "Copié";
          button.setAttribute("aria-label", "Réponse copiée");
          status.textContent = "";
        } catch {
          status.textContent = "Copie bloquée. Sélectionnez le texte pour le copier.";
        }
        button.timer = setTimeout(() => {
          label.textContent = "Copier";
          button.setAttribute("aria-label", "Copier la réponse");
          button.classList.remove("done");
          status.textContent = "";
        }, 2600);
      };
      return () => clearTimeout(button.timer);
    }
    """,
)


def copy_reply(text: str, key: str) -> None:
    _COPY(data={"text": text}, key=key)
