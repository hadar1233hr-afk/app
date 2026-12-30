import requests, re, html, io, os, time, json, hashlib, pathlib
from PIL import Image, ImageOps
from urllib.parse import quote
s=requests.Session()
s.headers['User-Agent']='ShoreGallery/1.0 (https://github.com/hadar1233hr-afk/app)'
assets=pathlib.Path('assets')
assets.mkdir(exist_ok=True)
items=[]
seen=set()
hashes=[]
size=0
def candidates():
 for term in ['beach people umbrellas aerial','crowded beaches','people walking on beach sunset','Beach umbrellas','aerial view crowded beach','Beaches of Copacabana','People on beaches','beach crowd summer','beach umbrellas Italy','people on the beach aerial','beach parasols','People on beaches in France','People on beaches in Spain','crowded beach umbrellas','beach people seaside pier','beach crowds aerial coast','beach sunset silhouettes people','people on beach sandcastles','beach people umbrellas sea']:
  for offset in (0,40):
   params=dict(action='query',format='json',prop='imageinfo',iiprop='url|extmetadata|size|mime',iiextmetadatafilter='Artist|LicenseShortName|LicenseUrl|Attribution|Restrictions|Credit')
   if term[0].isupper():
    if offset:break
    params.update(generator='categorymembers',gcmtitle='Category:'+term,gcmtype='file',gcmlimit=50)
   else:params.update(generator='search',gsrsearch=term+' filetype:bitmap',gsrnamespace=6,gsrlimit=40,gsroffset=offset)
   try:
    time.sleep(0.6)
    data=s.get('https://commons.wikimedia.org/w/api.php',params=params,timeout=25).json()
    pages=data.get('query',{}).get('pages',{})
    print(term,len(pages),data.get('error',{}).get('code',''))
    for p in sorted(pages.values(),key=lambda p:p.get('index',0)):
     if p['pageid'] in seen:continue
     seen.add(p['pageid'])
     yield p
   except Exception as e:print(str(e)[:130])
def clean(x):return ' '.join(html.unescape(re.sub('<[^>]+>',' ',x)).split())
for p in candidates():
 try:
  title=p['title'][5:]
  if re.search(r'nud|naturist|bikini|swimsuit|topless|sexy|girl|portrait|child|model|fashion|woman|women|boy|baby|war\b|dead|soldier|military|army|navy|landing|erotic|advert|protest|painting|postcard|engraving|archive|map of|scan|book|drawing|publi[c]? domain|illustration|\\.pdf',title,re.I):continue
  if not re.search(r'beach|plage|playa|praia|spiaggia|strand|seaside|umbrella|parasol|copacabana|seashore|חוף',title,re.I):continue
  info=p['imageinfo'][0]
  if info['mime']!='image/jpeg' or not (450000<info['size']<19000000 and 1400<=info['width']<=10000 and 0.65<info['width']/info['height']<3):continue
  md={k:clean(v['value']) for k,v in info['extmetadata'].items()}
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
  im.thumbnail((2600,2400),Image.Resampling.LANCZOS)
  gray=list(im.resize((9,8)).convert('L').getdata())
  dh=sum((gray[j]>gray[j+1])<<j for j in range(72) if j%9!=8)
  if any((dh^h).bit_count()<6 for h in hashes):continue
  hashes.append(dh)
  idx=len(items)+1
  name=f'{idx:03d}.jpg'
  thumb='t'+name
  im.save(assets/name,quality=91,optimize=True)
  im.thumbnail((420,420))
  im.save(assets/thumb,quality=79)
  size+=(assets/name).stat().st_size+(assets/ thumb).stat().st_size
  credit='\n'.join([title,artist,lic,md.get('LicenseUrl') or 'https://creativecommons.org/publicdomain/zero/1.0/','https://commons.wikimedia.org/?curid='+str(p['pageid']),'Resized JPEG and thumbnail. Same license as original.'])
  items.append(dict(src=name,thumb=thumb,credit=credit))
  print('PHOTO',idx,size,title)
  if size>=95500000:break
 except Exception as e:print('skip',str(e)[:120])
print('TOTAL',len(items),size)
assert 94500000<=size<99600000
(assets/'items.js').write_text('const items='+json.dumps(items,ensure_ascii=False))
pathlib.Path('credits.txt').write_text('\n\n'.join(x['credit'] for x in items))
