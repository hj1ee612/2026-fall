"""Generate the promo voice-over, one mp3 per line, with Microsoft Edge neural TTS (edge-tts)."""
import asyncio, json, pathlib, edge_tts
HERE = pathlib.Path(__file__).parent
OUT = HERE / "vo"; OUT.mkdir(exist_ok=True)
VOICE, RATE = "ko-KR-SunHiNeural", "+12%"
async def main():
    for key, text in json.loads((HERE / "lines.json").read_text(encoding="utf-8")):
        await edge_tts.Communicate(text, VOICE, rate=RATE).save(str(OUT / f"{key}.mp3"))
        print("ok", key)
asyncio.run(main())
