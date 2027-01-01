#!/usr/bin/env python3
"""python make.py                                  research, direct and render a new video
python make.py --board examples/demo.json        render a hand-written storyboard (no API key)
python make.py --board X.json --stills 8         quick PNG-style check frames instead of a video"""
import argparse, json, shutil, tempfile, time
from pathlib import Path
from studio import redraw, modeler, library, audio, director, render, research, schema, shots, voice, creative

ROOT = Path(__file__).parent

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--board"); ap.add_argument("--stills", type=int); ap.add_argument("--out", default="output")
    ap.add_argument("--workers", type=int, default=2); ap.add_argument("--models", default=str(ROOT / "models"))
    args = ap.parse_args()
    cfg = json.loads((ROOT / "config.json").read_text())
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    history_file = ROOT / "state.json"
    story = None
    if args.board:
        board = json.loads(Path(args.board).read_text())
        errors, board = schema.validate(board, strict=False)
        if errors: raise SystemExit("\n".join(errors))
    else:
        story = research.pick(cfg, research.load_history(history_file))
        board = creative.direct(cfg, story)
    slug = time.strftime("%Y%m%d-%H%M%S")
    record = json.dumps({"source": story and story["link"], **board}, indent=1)
    (out / f"{slug}.json").write_text(record)
    library.attach(cfg, board)
    speech, words, env = voice.narrate(board, cfg, args.models, cfg["fps"])
    data = {"scenes": board["scenes"], "words": words, "env": env, "fps": cfg["fps"], "duration": len(speech) / voice.SR}
    data["shot"] = shots.capture(cfg, story, board)
    data["art"] = [] if args.board else redraw.make(cfg, board, words, data["shot"])
    # 3D designs only if nothing could be redrawn
    data["objects"] = [] if args.board or data["art"] else modeler.make(cfg, board, words)
    with render.Stage(data) as stage:
        events = stage.events
        if args.stills:
            for i in range(args.stills):
                (out / f"still{i:02d}.jpg").write_bytes(stage.shot(data["duration"] * (i + .5) / args.stills))
            return print("STILLS", out)
    work = Path(tempfile.mkdtemp())
    audio.mix(speech, events, work / "mix.wav")
    video = out / f"{slug}.mp4"
    render.render(data, work / "mix.wav", video, work, args.workers)
    shutil.rmtree(work)
    if story:
        history = research.load_history(history_file) + [{"title": story["title"], "link": story["link"]}]
        history_file.write_text(json.dumps(history[-500:], indent=1))
    print(f"VIDEO {video}  {data['duration']:.1f}s  {len(board['scenes'])} scenes  {sum(len(s['beats']) for s in board['scenes'])} beats")

if __name__ == "__main__":
    main()
