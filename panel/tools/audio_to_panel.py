"""Turn a film's audio check into what the panel shows: one preview picture and qc lines.

usage: python audio_to_panel.py <film dir> <preview.jpg>   (prints the qc fields as JSON)
"""
import json, sys
from pathlib import Path
import cv2

d, out = Path(sys.argv[1]), sys.argv[2]
a = cv2.imread(str(d / "film-spec-1.png"))
b = cv2.imread(str(d / "film-closeups.png"))
if b is not None:
    b = cv2.resize(b, (a.shape[1], int(b.shape[0] * a.shape[1] / b.shape[1])))
    a = cv2.vconcat([a, b])
cv2.imwrite(out, a, [cv2.IMWRITE_JPEG_QUALITY, 82])
r = json.loads((d / "film-audio.json").read_text())
q = json.loads((d / "film-qc.json").read_text())
qc = {"Ses kontrolü": f"{r['events']} olay ölçüldü, {len(r['flagged'])} işaretli"}
sp = r.get("speech", {})
if "kayıp" in sp:
    qc["Konuşma testi"] = f"Yalnız anlatım %{sp['anlatım']['oran']} · karışım %{sp['karışım']['oran']} kelime eşleşmesi"
elif sp:
    qc["Konuşma testi"] = "Atlandı: " + sp.get("skipped", "")
if r["warnings"]:
    qc["Ses uyarıları"] = " · ".join(r["warnings"])
if r["flagged"]:
    qc["İşaretli olaylar"] = ", ".join(f"{x['do']} {x['t']:.1f} sn ({'; '.join(x['flags'])})" for x in r["flagged"][:8])
qc["Render + kontrol"] = f"{q['render_and_check_seconds']:.0f} sn"
print(json.dumps(qc, ensure_ascii=False))
