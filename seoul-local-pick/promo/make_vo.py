"""Generate the promo voice-over, one mp3 per line, with Microsoft Edge neural TTS (edge-tts).
Usage: make_vo.py [lines.json] [out dir] [voice] [rate]"""
import asyncio, json, pathlib, sys, edge_tts
HERE = pathlib.Path(__file__).parent
LINES = HERE / (sys.argv[1] if len(sys.argv) > 1 else "lines.json")
OUT = HERE / (sys.argv[2] if len(sys.argv) > 2 else "vo"); OUT.mkdir(exist_ok=True)
VOICE = sys.argv[3] if len(sys.argv) > 3 else "ko-KR-SunHiNeural"
RATE = sys.argv[4] if len(sys.argv) > 4 else "+12%"
async def main():
    for key, text in json.loads(LINES.read_text(encoding="utf-8")):
        await edge_tts.Communicate(text, VOICE, rate=RATE).save(str(OUT / f"{key}.mp3"))
        print("ok", key)
asyncio.run(main())
