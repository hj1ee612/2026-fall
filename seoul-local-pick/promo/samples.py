"""List Korean edge-tts voices and make one sample per voice (same sentence)."""
import asyncio, pathlib, edge_tts
OUT = pathlib.Path(__file__).parent / "samples"; OUT.mkdir(exist_ok=True)
TEXT = "가이드북 속 서울 말고, 한국인이 진짜 먹고, 놀고, 사는 서울이 궁금하다면. 서울 로컬픽."
async def main():
    vs = [v for v in await edge_tts.list_voices() if v["Locale"].startswith("ko-")]
    for v in vs:
        name = v["ShortName"]; print(name, v["Gender"])
        await edge_tts.Communicate(TEXT, name, rate="+12%").save(str(OUT / f"{name}.mp3"))
asyncio.run(main())
