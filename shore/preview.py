import requests, re, html, io, os, time, json, hashlib, pathlib
from PIL import Image, ImageOps
from urllib.parse import quote
s=requests.Session()
s.headers['User-Agent']='TogetherGallery/1.0 (https://github.com/hadar1233hr-afk/app)'
assets=pathlib.Path('assets')
assets.mkdir(exist_ok=True)
items=[]
seen=set()
hashes=[]
size=0
def candidates():
 for term in ['@Couple on the beach','@Couple at the beach','@Couple on beach','@Couple by the sea','@Couple at beach','@A couple on the beach','@Beach couple','@Happy couple','@Senior couple','@Couple enjoying','@Couple walking','@A couple walking','@A couple enjoying','@Couple looking','@Couple standing','@Couple sitting','@Couple in love','@Bride and groom on','@Wedding couple','@Couple watching','@Young couple','@Couple at sunset','@Couple at the sea','Couples on beaches','Couples at beaches','Beach weddings','Couples by the sea','couple beach portrait','couple on beach sunset','older couple seaside','couple ocean coast','couple beach close up']:
  for offset in (0,40):
   params=dict(action='query',format='json',prop='imageinfo',iiprop='url|extmetadata|size|mime',iiextmetadatafilter='Artist|LicenseShortName|LicenseUrl|Attribution|Restrictions|Credit|ImageDescription')
   if term.startswith('@'):
    if offset:break
    params.update(generator='allimages',gaiprefix=term[1:],gailimit=50)
   elif term[0].isupper():
    if offset:break
    params.update(generator='categorymembers',gcmtitle='Category:'+term,gcmtype='file',gcmlimit=100)
   else:params.update(generator='search',gsrsearch=term+' filetype:bitmap',gsrnamespace=6,gsrlimit=40,gsroffset=offset)
   try:
    time.sleep(0.6)
    data=s.get('https://commons.wikimedia.org/w/api.php',params=params,timeout=25).json()
    pages=data.get('query',{}).get('pages',{})
    print(term,len(pages),data.get('error',{}).get('code',''))
    for p in sorted(pages.values(),key=lambda p:p.get('index',0)):
     if p['pageid'] in seen:continue
     seen.add(p['pageid'])
     if term[0].isupper():p['category']=term
     p["term"]=term
     yield p
   except Exception as e:print(str(e)[:130])
def clean(x):return ' '.join(html.unescape(re.sub('<[^>]+>',' ',x)).split())
counts={}
for p in candidates():
 if counts.get(p["term"],0)>=30:continue
 try:
  title=p['title'][5:]
  if re.search(r'kiss|embrac|hugging|bedroom|swim|intimate|pride|gay|lesbian|festival|church|religio|christ|muslim|temple|cross |statue|sculpture|monument|teen|kids|school|empty|naturism|unsplash|nud|naturist|bikini|swimsuit|topless|sexy|girl|child|model|fashion|woman|women|boy|baby|war\b|dead|soldier|military|army|navy|landing|erotic|advert|protest|painting|postcard|engraving|archive|map of|scan|book|drawing|publi[c]? domain|illustration|\\.pdf',title,re.I):continue
  info=p['imageinfo'][0]
  if info['mime']!='image/jpeg' or not (160000<info['size']<19000000 and 850<=info['width']<=10000 and 0.65<info['width']/info['height']<3):continue
  md={k:clean(v['value']) for k,v in info['extmetadata'].items()}
  desc=title+' '+md.get('ImageDescription','')+' '+p.get('category','')
  if not re.search(r'couple|bride and groom|newlywed|husband and wife|paar |pareja|coppia|casal |spouses',desc,re.I) or not re.search(r'beach|seaside|shore|coast|ocean|by the sea|at the sea|plage|playa|strand |praia|spiaggia',desc,re.I):continue
  lic=md.get('LicenseShortName','')
  if not re.fullmatch(r'CC (?:BY|BY-SA) [1234]\.0|CC BY(?:-SA)? 2\.5|CC0',lic):continue
  artist=md.get('Attribution') or md.get('Artist')
  if not artist or md.get('Restrictions') or len(artist)>400:continue
  url=info['url']
  if not url.startswith('https://upload.wikimedia.org/wikipedia/commons/'):continue
  time.sleep(0.45)
  resp=s.get(url,timeout=25)
  if resp.status_code==429:time.sleep(6);continue
  resp.raise_for_status()
  im=ImageOps.exif_transpose(Image.open(io.BytesIO(resp.content))).convert('RGB')
  im.thumbnail((165,145),Image.Resampling.LANCZOS)
  gray=list(im.resize((9,8)).convert('L').getdata())
  dh=sum((gray[j]>gray[j+1])<<j for j in range(72) if j%9!=8)
  if any((dh^h).bit_count()<6 for h in hashes):continue
  hashes.append(dh)
  idx=len(items)+1
  import base64
  buf=io.BytesIO()
  im.save(buf,'JPEG',quality=68)
  print("VIEW",p["pageid"],base64.b64encode(buf.getvalue()).decode())
  items.append(idx)
  if idx>=100:break
 except Exception as e:print('skip',str(e)[:120])
print('TOTAL',len(items))
