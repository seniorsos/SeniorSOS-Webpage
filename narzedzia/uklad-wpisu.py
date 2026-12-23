#!/usr/bin/env python3
"""Układ wpisu 5.0 „Bordo i zieleń”.

Użycie:  python3 narzedzia/uklad-wpisu.py blog/nazwa-wpisu/index.html [kolejne pliki]

Dodaje do gotowego wpisu: spis treści, podpisy kolumn dla tabel na telefonie,
panel „Z mojego doświadczenia” ze zdjęciem, kursywę w drugiej części tytułu,
podpis autora i nowy krój pisma. Nie zmienia ani jednego zdania.
Można uruchomić kilka razy: gotowych elementów nie dubluje.
"""
import re, sys, unicodedata

POMIN = re.compile(r'^(Szybka odpowiedź|Powiązane|Siła dowodów|W następnej|Na koniec|Bezpłatny poradnik|Znasz t|Godzina \d|\d{1,2}[:.]\d\d|Pierwszy wieczór|Jedna rzecz)')
FOTO = ('<picture><source type="image/webp" srcset="/assets/v5/pawel-rutkowski-avatar-192.webp">'
        '<img class="story__face" src="/assets/v5/pawel-rutkowski-avatar-192.jpg" width="192" height="192" '
        'alt="Paweł Rutkowski" loading="lazy" decoding="async"></picture>')
AUTOR = '<p class="article__meta article__byline"><a href="/o-mnie/" rel="author">Paweł Rutkowski</a> · Twórca SeniorSOS.health</p>'

def czysty(t):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', t).replace('&nbsp;', ' ')).strip()

def slug(t):
    t = czysty(t).lower().replace('ł', 'l')
    t = unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode()
    t = re.sub(r'[^a-z0-9]+', '-', t).strip('-')
    return t[:60].rsplit('-', 1)[0] if len(t) > 60 else t

def tytul(m):
    a, t, b = m[1], m[2], m[3]
    if '<em>' in t: return m[0]
    c = re.search(r'„[^”]+”$', t)
    if c and re.search(r'zamiast(\s|&nbsp;)$', t[:c.start()]):
        return f'{a}{t[:c.start()]}<em>{c[0]}</em>{b}'
    c = re.match(r'(.*?(?::| —))(?:\s)(.+)$', t, re.S)
    return f'{a}{c[1]} <em>{c[2]}</em>{b}' if c else m[0]

def tabela(m):
    t = m[0]
    naglowki = [czysty(x).replace('"', '&quot;') for x in re.findall(r'(?s)<th[^>]*>(.*?)</th>', re.split(r'<tbody', t)[0])]
    if not naglowki or 'data-l=' in t or 'colspan' in t or 'rowspan' in t: return t
    def wiersz(r):
        i = iter(naglowki)
        return re.sub(r'<td(?=[ >])', lambda _: f'<td data-l="{next(i, "")}"', r[0])
    glowa, reszta = t.split('<tbody', 1)
    return glowa + '<tbody' + re.sub(r'(?s)<tr.*?</tr>', wiersz, reszta)

def wpis(s):
    s = re.sub(r'gelasio-(latin|latin-ext)-400-normal', r'newsreader-\1-400-normal', s)
    s = re.sub(r'(<meta name="theme-color" content=")[^"]*', r'\1#FAF1EA', s)
    s = re.sub(r'tokens\.css\?v=\d+', 'tokens.css?v=5', s)
    s = re.sub(r'main\.css\?v=\d+', 'main.css?v=6', s)
    if '<article class="article">' not in s or 'article__body' not in s: return s
    a = s.index('<main'); b = s.index('</article>', a)
    glowa, tresc, reszta = s[:a], s[a:b], s[b:]
    if 'nighthead' not in tresc:
        tresc = re.sub(r'(?s)(<h1[^>]*>)(.*?)(</h1>)', tytul, tresc, count=1)
        if 'article__byline' not in tresc:
            tresc = tresc.replace('</h1>', '</h1>\n      ' + AUTOR, 1)
    k = tresc.index('article__body')
    przed, body = tresc[:k], tresc[k:]
    body = re.sub(r'(?s)(?<!<div class="prose">)(<div class="prose"[^>]*>\s*)?(<table>.*?</table>)',
                  lambda m: m[0] if m[1] else '<div class="prose">' + m[2] + '</div>', body)
    body = re.sub(r'(?s)<table>.*?</table>', tabela, body)
    uzyte, spis = set(), []
    def h2(m):
        attr, t = m[1], m[2]
        i = re.search(r'id="([^"]+)"', attr)
        if i: ident = i[1]
        else:
            ident = baza = slug(t) or 'sekcja'; n = 2
            while ident in uzyte or f'id="{ident}"' in s: ident = f'{baza}-{n}'; n += 1
            attr += f' id="{ident}"'
        uzyte.add(ident)
        if not POMIN.match(czysty(t)): spis.append((ident, re.sub(r'</?(a|strong|em)[^>]*>', '', t)))
        return f'<h2{attr}>{t}</h2>'
    if 'class="toc"' not in body:
        # nagłówki w ramkach (quick, alarm) nie trafiają do spisu
        czesci = re.split(r'(?s)(<div class="(?:quick|alarm)[^"]*"[^>]*>.*?</div>)', body)
        body = ''.join(c if i % 2 else re.sub(r'(?s)<h2([^>]*)>(.*?)</h2>', h2, c) for i, c in enumerate(czesci))
        q = re.search(r'(?s)<div class="quick">.*?</div>', body)
        if q and len(spis) > 3:
            nav = '\n      <nav class="toc" aria-label="Spis treści"><p>W tym poradniku</p><ol class="toc__list">' + ''.join(f'<li><a href="#{i}">{t}</a></li>' for i, t in spis) + '</ol></nav>'
            body = body[:q.end()] + nav + body[q.end():]
    if 'class="story"' not in body:
        body = re.sub(r'(?s)(<h2[^>]*>Z(?:&nbsp;| )mojego doświadczenia</h2>)(.*?)(?=\s*<(?:h2|div|aside|section)\b)',
                      lambda m: f'<section class="story">{FOTO}<div>{m[1]}{m[2]}</div></section>', body, count=1)
    return glowa + przed + body + reszta

if __name__ == '__main__':
    for f in sys.argv[1:]:
        s = open(f, encoding='utf-8').read(); n = wpis(s)
        if n != s: open(f, 'w', encoding='utf-8').write(n)
        print('zmieniono' if n != s else 'bez zmian', f)
