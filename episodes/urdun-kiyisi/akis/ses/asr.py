import json, re, difflib, numpy as np, subprocess as sp, sys
from faster_whisper import WhisperModel
TR = str.maketrans("İIŞĞÜÖÇÂ", "iışğüöçâ")
norm = lambda s: re.sub(r"[^\w\s]", " ", s.translate(TR).lower()).split()
j = json.load(open('../jo/story-flow.json'))
ref = norm(" ".join(s["line"] for s in j["scenes"]))
mdl = WhisperModel("small", device="cpu", compute_type="int8")
def words(audio):
    seg, _ = mdl.transcribe(audio, language="tr", beam_size=1, vad_filter=False)
    return norm(" ".join(s.text for s in seg))
voice = np.load('voice.npy').astype(np.float32)
mix = np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i','mix.wav','-ac','1','-ar','16000','-f','f32le','-']), np.float32)
v16 = voice[::3].copy()                      # 48 kHz -> 16 kHz (whisper input)
out = {}
for name, a in (("anlatım", v16 / (np.abs(v16).max() + 1e-9) * 0.9), ("karışım", mix)):
    w = words(a)
    sm = difflib.SequenceMatcher(None, ref, w)
    ok = sum(b.size for b in sm.get_matching_blocks())
    out[name] = dict(dogru=ok, toplam=len(ref), oran=round(ok / len(ref) * 100, 1))
    diff = [(ref[i1:i2], w[j1:j2]) for op, i1, i2, j1, j2 in sm.get_opcodes() if op != 'equal']
    out[name]["farklar"] = [" ".join(a) + " → " + " ".join(b) for a, b in diff][:20]
json.dump(out, open('asr.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))
