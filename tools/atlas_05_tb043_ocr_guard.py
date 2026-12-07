#!/usr/bin/env python3
"""Experimental, reference-free OCR abstention. Never truncate or repair recognised text."""
import math,unicodedata,re,statistics
LIMITS={"masthead":120,"heading":400}
def letter_is_greek(c):
    return c.isalpha() and "GREEK" in unicodedata.name(c,"")
def guard(text,words,width,height,kind,features):
    # These engineering bounds are predeclared, not tuned to TB042 or any holdout.
    chars=len("".join(text.split()))
    letters=[c for c in text if c.isalpha()]
    reasons=[]
    if not chars:reasons.append("empty")
    if kind not in LIMITS:reasons.append("out_of_scope")
    elif chars>LIMITS[kind]:reasons.append("scope_length")
    if letters and sum(letter_is_greek(c) for c in letters)/len(letters)<0.60:reasons.append("script_mismatch")
    valid=[w for w in words if w["text"].strip() and w["width"]>0 and w["height"]>0 and 0<=w["confidence"]<=100]
    if not valid:reasons.append("no_valid_boxes")
    if valid:
        if any(w["left"]<0 or w["top"]<0 or w["left"]+w["width"]>width or w["top"]+w["height"]>height for w in valid):reasons.append("box_bounds")
        if statistics.median(w["confidence"] for w in valid)<35:reasons.append("low_confidence")
        # A generous upper limit of six non-space glyphs per glyph-height of width.
        capacity=sum(max(1,math.ceil(6*w["width"]/w["height"])) for w in valid)
        if chars>capacity:reasons.append("box_character_density")
        token_chars=sum(len("".join(w["text"].split())) for w in valid)
        if token_chars!=chars:reasons.append("text_box_disagreement")
    else:capacity=0
    # Image-derived proxy (not a font size ground truth). Only apply where the
    # component measurement and observed ink-band count are meaningful.
    component=features.get("median_component_height_px")
    bands=features.get("horizontal_ink_bands",0)
    geometry_capacity=None
    if component and component>=3 and bands:
        geometry_capacity=math.ceil(8*features["width"]/component*min(bands,features["height"]/component+1))
        if chars>geometry_capacity:reasons.append("image_character_density")
    return dict(accepted=not reasons,reasons=reasons,chars=chars,box_capacity=capacity,geometry_capacity=geometry_capacity)
def selftest():
    w=dict(text="ΤΙΤΛΟΣ",left=10,top=10,width=180,height=40,confidence=90)
    f=dict(width=220,height=80,median_component_height_px=30,horizontal_ink_bands=1)
    assert guard("ΤΙΤΛΟΣ",[w],220,80,"masthead",f)["accepted"]
    assert "scope_length" in guard("Α"*121,[dict(w,text="Α"*121)],220,80,"masthead",f)["reasons"]
    assert "box_character_density" in guard("Α"*40,[dict(w,text="Α"*40,width=8)],220,80,"masthead",f)["reasons"]
    assert "low_confidence" in guard("ΤΙΤΛΟΣ",[dict(w,confidence=10)],220,80,"masthead",f)["reasons"]
    assert "script_mismatch" in guard("ABCDEF",[dict(w,text="ABCDEF")],220,80,"masthead",f)["reasons"]
    assert "box_bounds" in guard("ΤΙΤΛΟΣ",[dict(w,left=200)],220,80,"masthead",f)["reasons"]
    assert "text_box_disagreement" in guard("ΤΙΤΛΟΣΧ",[w],220,80,"masthead",f)["reasons"]
    assert not guard("",[],220,80,"masthead",f)["accepted"]
    assert not guard("ΤΙΤΛΟΣ",[w],220,80,"body",f)["accepted"]
if __name__=="__main__":
    selftest();print("TB043_GUARD_FIXTURES_PASS")
