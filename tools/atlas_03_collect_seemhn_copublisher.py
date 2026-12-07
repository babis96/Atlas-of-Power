#!/usr/bin/env python3
"""Independent co-publisher SEEMHN downloads; never retry the blocked Greek host."""
import argparse, pathlib
import atlas_03_collect_seemhn as base
PUBLISHERS={
"nbs":("https://www.nbs.rs/en/drugi-nivo-navigacije/publikacije-i-istrazivanja/seemhn/seemhn-dctf/seemhn-dctf-download/","https://www.nbs.rs/export/sites/NBS_site/documents/publikacije/konferencije/seemhn_dctf/Data_3_GREECE.xlsx"),
"albania":("https://www.bankofalbania.org/Publications/SEEMHN/SEEMHN_Data_Volume/","https://www.bankofalbania.org/rc/doc/Data_3_GREECE_15397.xlsx")
}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--publisher",choices=PUBLISHERS,required=True)
    p.add_argument("--out",type=pathlib.Path,required=True)
    a=p.parse_args()
    base.SOURCE,base.URL=PUBLISHERS[a.publisher]
    base.collect(a.out)
