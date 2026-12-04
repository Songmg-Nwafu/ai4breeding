#!/usr/bin/env python3
import argparse,pathlib,sys
from urllib.parse import urlsplit,unquote
from bs4 import BeautifulSoup
ap=argparse.ArgumentParser();ap.add_argument('site',type=pathlib.Path);ap.add_argument('--baseurl',default='');a=ap.parse_args();root=a.site.resolve();errors=[];n=0
for f in root.rglob('*.html'):
    soup=BeautifulSoup(f.read_text(encoding='utf8'),'html.parser');n+=1
    for el in soup.select('[href], [src]'):
        for attr in ('href','src'):
            if not el.has_attr(attr):continue
            value=el[attr];p=urlsplit(value)
            if p.scheme or p.netloc:continue
            path=unquote(p.path)
            if path.startswith('/'):
                if a.baseurl and not (path==a.baseurl or path.startswith(a.baseurl+'/')):errors.append(f'{f}: missing baseurl {value}');continue
                dest=root/path[len(a.baseurl):].lstrip('/')
            elif path:dest=f.parent/path
            else:dest=f
            if dest.is_dir():dest=dest/'index.html'
            if not dest.is_file():errors.append(f'{f.relative_to(root)} -> {value}')
            elif p.fragment and dest.suffix=='.html':
                target=BeautifulSoup(dest.read_text(encoding='utf8'),'html.parser')
                if not target.find(id=p.fragment):errors.append(f'{f.relative_to(root)} -> missing anchor {value}')
if errors:sys.exit('\n'.join(errors))
print(f'Internal link/anchor validation passed for {n} HTML pages.')
