# Minis+ IPA build

Personal, unofficial build pipeline for [OpenMinis](https://github.com/OpenMinis/OpenMinis)
(GPL-3.0), pinned at upstream commit `91901db77349579890c2449d607a19e93caf5274`.

Why: the App Store build was removed and its bundled Codex client version
(0.159.0) is too old for OpenAI to list GPT-6.2 / GPT-6.3 models under
ChatGPT-subscription (Codex OAuth) sign-in. `patch.py` bumps that version to
0.177.3, adds the new model entries, and re-identifies the app as
`com.pilipala9919.openminis` / "Minis+" 1.16.1 so it coexists with the
original App Store install.

The GitHub Actions workflow checks out upstream with submodules, applies
the patch, builds the native dependencies and an unsigned Release IPA, and
publishes it as a Release asset. Sign it yourself (SideStore/AltStore)
before installing. Claude OAuth identifier is left empty, so Claude
subscription sign-in does not work in this build; API keys do.
