"""Adapte le cadre DEVX au clavier sans réexécuter l'application."""

import streamlit as st

_VIEWPORT = st.components.v2.component(
    "devx_mobile_viewport",
    js="""
    export default function () {
      const root = document.documentElement;
      const view = window.visualViewport;
      const mobile = matchMedia("(pointer: coarse), (max-width: 970px)");
      const controller = new AbortController();
      const options = {signal: controller.signal};
      let frame;
      let composer;
      const resize = new ResizeObserver(schedule);

      function reset() {
        root.removeAttribute("data-devx-keyboard");
        root.style.removeProperty("--devx-view-height");
        root.style.removeProperty("--devx-view-top");
      }

      function update() {
        const field = document.activeElement;
        // Le cadre du message grandit quand le texte passe à la ligne.
        const box = mobile.matches && field?.closest(".st-key-chat_box");
        if (box !== composer) {
          resize.disconnect();
          if (box) resize.observe(box);
          composer = box;
        }
        if (!mobile.matches || (view && view.scale > 1.02)) {
          reset();
          return;
        }
        const editing = field?.matches(
          "input:not([readonly]), textarea:not([readonly]), [contenteditable=true]"
        );
        // Certains navigateurs réduisent seulement la fenêtre visuelle.
        // Après la perte du focus, attendre la fermeture effective du clavier.
        const height = view?.height ?? window.innerHeight;
        const covered = window.innerHeight - height > 80;
        const closing = covered && root.hasAttribute("data-devx-keyboard");
        if (closing || (editing && (covered || height < 300))) {
          root.dataset.devxKeyboard = height < 240 ? "compact" : "open";
          root.style.setProperty("--devx-view-height", height + "px");
          root.style.setProperty("--devx-view-top", (view?.offsetTop ?? 0) + "px");
        } else {
          reset();
        }
        if (editing) {
          const target = box || field;
          target.scrollIntoView({block: "nearest", inline: "nearest", behavior: "instant"});
        }
      }

      function schedule() {
        cancelAnimationFrame(frame);
        frame = requestAnimationFrame(update);
      }
      document.addEventListener("focusin", schedule, options);
      document.addEventListener("focusout", schedule, options);
      window.addEventListener("resize", schedule, options);
      view?.addEventListener("resize", schedule, options);
      view?.addEventListener("scroll", schedule, options);
      schedule();
      return () => {
        controller.abort();
        resize.disconnect();
        cancelAnimationFrame(frame);
        reset();
      };
    }
    """,
)


def mobile_viewport() -> None:
    _VIEWPORT(key="mobile_viewport")
