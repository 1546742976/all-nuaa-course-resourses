from pathlib import Path
import json, re, sys, pymupdf as fitz
ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'临时构建'
FINAL='--正式' in sys.argv

def create(part,source,dest,target,target_part,prefix):
    mapping=json.loads((WORK/target_part/'pdf_page_map.json').read_text(encoding='utf8'))
    pdf=fitz.open(WORK/part/(source+'-审校预览.pdf'))
    added=0
    keys=[key for key in mapping if re.fullmatch(prefix+r'-\d+',key)]
    for page in pdf:
        for token in keys:
            for rect in page.search_for(token):
                page.insert_link({'kind':fitz.LINK_GOTOR,'from':rect,'file':target+'.pdf','page':mapping[token]-1,'to':fitz.Point(0,0)})
                added+=1
    temp=WORK/part/(dest+'-临时.pdf'); result=ROOT/(dest+'.pdf') if FINAL else WORK/part/(dest+'-互链预览.pdf')
    pdf.save(temp,garbage=4,deflate=True);pdf.close()
    pdf=fitz.open(temp)
    encoded='<FEFF'+(target+'.pdf').encode('utf-16-be').hex().upper()+'>'
    for page in pdf:
        for link in page.get_links():
            if link.get('kind')==fitz.LINK_GOTOR:
                pdf.xref_set_key(link['xref'],'A/F',encoded)
    pdf.subset_fonts()
    pdf.save(result,garbage=4,deflate=True,use_objstms=1);pdf.close();temp.unlink()
    print(part,'互链',added,'预览',result)

create('讲义','讲义','讲义','题目与解答','题册','P')
create('题册','题目与解答','题目与解答','讲义','讲义','K')
