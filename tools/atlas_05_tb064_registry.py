import json,sys,hashlib
from pathlib import Path
from PIL import Image
A=Path("docs/atlas-05")
def fp(b):return dict(bytes=len(b),sha1=hashlib.sha1(b).hexdigest(),sha256=hashlib.sha256(b).hexdigest())
def read(p):return json.loads(Path(p).read_bytes())
def main(folder):
    folder=Path(folder); r=read(A/"ocr_reference_exclusion_registry_009.json")
    assert (len(r["artifact_images"]),len(r["hashes"]),len(r["manifest_sha256"]))==(277,609,19)
    assert all(fp((A/n).read_bytes())["sha256"]==h for n,h in r["manifest_sha256"].items())
    man=A/"tb064-agri-visual.json";v=read(man); d=read(folder/"report.json")
    assert len(d)==4 and sum(x["state"]=="retrieved_pending_visual_review" for x in d)==1
    x=next(x for x in d if x["state"]=="retrieved_pending_visual_review")
    assert x["id"]=="agri-8" and x["actual_pdf_pages"]==26 and x["license"]=="CC-BY-4.0" and x["license_url"]=="https://creativecommons.org/licenses/by/4.0/"
    assert x["family"] not in r["labels"] and x["catalogue"] not in r["urls"] and x["url"] not in r["urls"]
    f=fp((folder/"agri-8.pdf").read_bytes());seen=set(r["hashes"])
    assert f==x["source_fingerprint"] and f["sha256"]==v["source_sha256"] and not {f["sha1"],f["sha256"]}&seen
    seen.update((f["sha1"],f["sha256"]));images={}
    assert [p["page"] for p in x["images"]]==[1,2,3,25,26]
    for p in x["images"]:
        path=folder/p["path"];h=fp(path.read_bytes());assert all(h[k]==p[k] for k in h) and not {h["sha1"],h["sha256"]}&seen
        with Image.open(path) as im: dimensions=list(im.size);im.verify()
        seen.update((h["sha1"],h["sha256"]));images[p["page"]]=h["sha256"]
        r["artifact_images"].append(dict(publication=x["family"],catalogue=x["catalogue"],url=x["url"],path=p["path"],file=p["path"],artifact=16136674941,license=x["license"],license_url=x["license_url"],attribution=x["attribution"],domain="historical",state="acquired_rehashed_visual_screened",sha1=h["sha1"],sha256=h["sha256"],source_sha1=f["sha1"],source_sha256=f["sha256"],pdf_page=p["page"],dimensions=dimensions,reference_kind="Selected historical page; no automatic OCR or issue count",source_fingerprint_status="Original PDF independently rehashed",image_fingerprint_status="Independently rehashed TB064"))
        r["labels"].append(p["path"])
    assert images[1]==v["volume_title_page"]["image_sha256"] and images[2]==v["issue_start"]["image_sha256"] and images[3]==v["negative"]["right_sha256"]
    r["labels"].append(x["family"]);r["urls"].extend((x["catalogue"],x["url"]))
    r["hashes"]=sorted(seen);r["urls"]=sorted(set(r["urls"]));r["labels"]=sorted(set(r["labels"]));r["manifest_sha256"][man.name]=fp(man.read_bytes())["sha256"]
    assert (len(r["artifact_images"]),len(r["hashes"]),len(r["manifest_sha256"]))==(282,621,20)
    r["scope"]="277 prior images/crops plus 5 selected CC BY 4.0 pages of Ελληνική Γεωργία 8, 1887. One complete original 26 pages. No automatic OCR or transition certification."
    (A/"ocr_reference_exclusion_registry_010.json").write_text(json.dumps(r,ensure_ascii=False,separators=(",",":"))+"\n")
    print("TB064_REGISTRY_PASS",282,621,20)
if __name__=="__main__":main(sys.argv[1])
