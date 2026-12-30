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
 for term in ['Crowded beaches','People on beaches','People at beaches','People on beaches in Italy','People on beaches in Spain','People on beaches in the United States','People on beaches in France','People on beaches in Israel','People walking on beaches','People on beaches in Brazil','Beach umbrellas','beach crowds','crowded beaches','beach people umbrellas aerial','People on beaches in Australia','People on beaches in Germany','Beachgoers','People at the beach','Beach chairs','Copacabana Beach','Ipanema Beach','Bondi Beach','Brighton beach','Waikiki Beach','Santa Monica State Beach','South Beach, Miami Beach','Aerial photographs of beaches','Beaches of Tel Aviv','Nice beaches','Bournemouth Beach','Venice Beach, Los Angeles','Beaches of Rio de Janeiro','aerial view crowded beach']:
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
     if term.startswith(('People','Crowded')):p['category']=term
     yield p
   except Exception as e:print(str(e)[:130])
def clean(x):return ' '.join(html.unescape(re.sub('<[^>]+>',' ',x)).split())
for p in candidates():
 try:
  title=p['title'][5:]
  if re.search(r'empty|naturism|unsplash|nud|naturist|bikini|swimsuit|topless|sexy|girl|portrait|child|model|fashion|woman|women|boy|baby|war\b|dead|soldier|military|army|navy|landing|erotic|advert|protest|painting|postcard|engraving|archive|map of|scan|book|drawing|publi[c]? domain|illustration|\\.pdf',title,re.I):continue
  if not re.search(r'beach|plage|playa|praia|spiaggia|strand|seaside|umbrella|parasol|copacabana|seashore|חוף',title+' '+p.get('category',''),re.I):continue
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
  im.save(assets/name,quality=93,optimize=True)
  if size+(assets/name).stat().st_size>99000000: 
   (assets/name).unlink()
   continue
  im.thumbnail((420,420))
  im.save(assets/thumb,quality=79)
  size+=(assets/name).stat().st_size+(assets/ thumb).stat().st_size
  credit='\n'.join([title,artist,lic,md.get('LicenseUrl') or 'https://creativecommons.org/publicdomain/zero/1.0/','https://commons.wikimedia.org/?curid='+str(p['pageid']),'Resized JPEG and thumbnail. Same license as original.'])
  items.append(dict(src=name,thumb=thumb,credit=credit))
  print('PHOTO',idx,size,p['pageid'],title)
  if size>=94600000:break
 except Exception as e:print('skip',str(e)[:120])
print('TOTAL',len(items),size)
assert 94500000<=size<99600000
(assets/'items.js').write_text('const items='+json.dumps(items,ensure_ascii=False))
pathlib.Path('credits.txt').write_text('\n\n'.join(x['credit'] for x in items))
