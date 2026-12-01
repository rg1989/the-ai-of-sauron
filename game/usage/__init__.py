"""The host's Usage tab (docs/SPEC.md 5b "Usage", docs/contracts.md GET /api/usage): how much is left on each paid or
capped service, never a key.

view.py          UsageView: the three rows the route answers
voices.py        VoiceBalance: ElevenLabs' characters left, read with the stored key and kept 60 s
gemini_spend.py  GeminiSpend: every Gemini answer's tokens times a dated price, kept by UTC day in one file
"""
