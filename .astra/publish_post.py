#!/usr/bin/env python3
"""Publish WA Folders Markdown using the shared static layout.

Install this file beside the original sitelib.py and posts/ directory.
Usage: publish_post.py POST [--site DIR] [--dry-run] [--no-push].
Supports the existing title, slug, date, updated, description, sources and cta fields.
Dependencies in addition to sitelib: Beautiful Soup and Pillow.
"""
from __future__ import annotations

import argparse
import hashlib
import shutil
import subprocess
import sys
import json
import re
from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote

from bs4 import BeautifulSoup, Tag
from PIL import Image

BASE = "https://wafolders.com"
CSS = "/assets/css/site.css?v=20261130"
STORE = "https://chromewebstore.google.com/detail/hahfpdlfieloofgjhanljbbnakinfhil?utm_source=site&utm_medium=web&utm_campaign=nav"
PROTECTED = {"whatsapp-archived-chats-find-unarchive", "whatsapp-archived-chats-keep-coming-back",
             "como-desarquivar-conversa-whatsapp-web", "send-message-history-whatsapp-group"}


def node(markup):
    return BeautifulSoup(markup, "html.parser").find()


def link(url, label):
    return f'<a href="{escape(url, quote=True)}">{escape(label)}</a>'


def brand(home):
    return f'<a class="wordmark" href="{home}"><img src="/assets/icon-128.png" width="32" height="32" alt="">WA Folders</a>'


def chrome_button(original, pt):
    button = node(str(original)) if original else node(link(STORE, ""))
    button.attrs.pop("id", None)
    button["class"] = "action"
    button["data-goatcounter-click"] = button.get("data-goatcounter-click", "install")
    button.string = "Instalar no Chrome" if pt else "Add to Chrome"
    return button


def nav_items(pt):
    return ([("/pt-br/recursos/", "Recursos"), ("/pt-br/comparar/", "Comparar"), ("/pt-br/blog/", "Guias"),
             ("/pt-br/pro/", "Pro"), ("/pt-br/#faq", "Perguntas")] if pt else
            [("/features/", "Features"), ("/compare/", "Compare"), ("/guides/", "Guides"),
             ("/blog/", "Blog"), ("/pro/", "Pro"), ("/#faq", "FAQ")])


def navigation(soup, path, pt, original):
    home = "/pt-br/" if pt else "/"
    anchors = []
    for url, label in nav_items(pt):
        a = node(link(url, label))
        if url == path:
            a["aria-current"] = "page"
        anchors.append(str(a))
    items = "".join(anchors)
    header = node(f'<header class="sitebar"><div class="bar">{brand(home)}<nav class="bar-links" aria-label="{"Principal" if pt else "Main"}">{items}</nav>{chrome_button(original, pt)}<details class="mobile-menu"><summary aria-label="Menu"><span aria-hidden="true" class="menu-icon"></span></summary><nav aria-label="Menu">{items}</nav></details></div></header>')
    if soup.header:
        soup.header.decompose()
    old_skip = soup.body.select_one("a.skip")
    if old_skip:
        old_skip.decompose()
    if not soup.main.get("id"):
        soup.main["id"] = "main"
    skip = node(link("#"+soup.main["id"], "Pular para o conteúdo" if pt else "Skip to content"))
    skip["class"] = "skip-link"
    soup.body.insert(0, header)
    soup.body.insert(0, skip)


def group(title, links):
    return f'<div><h2>{title}</h2><ul>' + "".join(f'<li>{link(u,n)}</li>' for u,n in links) + '</ul></div>'


def footer(soup, pt):
    old = soup.footer
    # Keep original store URLs (including campaign strings), event names, and legal notices.
    stores = []
    if old:
        for a in old.select("a[href]"):
            url = a["href"]
            if not any(x in url for x in ("chromewebstore.google.com", "addons.mozilla.org", "microsoftedge.microsoft.com", "polar.sh")):
                continue
            if any(x["href"] == url and x.get("data-goatcounter-click") == a.get("data-goatcounter-click") for x in stores):
                continue
            a = node(str(a))
            if "convoshelf" in url: a.string = "ConvoShelf · Chrome"
            if "typed-kept" in url: a.string = "Typed & Kept · Chrome"
            stores.append(a)
    home = "/pt-br/" if pt else "/"
    comparisons = [("/wa-folders-vs-cooby/","WA Folders vs Cooby"),("/wa-folders-vs-weka/","WA Folders vs Weka"),
                   ("/wa-folders-vs-wa-folders-pro/","WA Folders vs boulify"),("/best-whatsapp-web-folder-extensions/","Extensões de pastas" if pt else "Folder extensions")]
    product = nav_items(pt)[:2] + [(home+"pro/","Grátis e Pro" if pt else "Free and Pro"),("/why-wa-folders/","Por que WA Folders?" if pt else "Why WA Folders?"),("/changelog/","Histórico de versões" if pt else "Changelog")]
    resources = ([("/pt-br/blog/","Guias e tutoriais"),("/pt-br/agente-de-ia/","Agente de IA")] if pt else
                 [("/guides/","Product guides"),("/blog/","WhatsApp help"),("/ai-agent/","AI agent setup")]) + [("/privacy.html","Privacidade" if pt else "Privacy"),("/llms.txt","Referência do produto" if pt else "Product reference")]
    langs = [(a["href"],a["hreflang"]) for a in soup.select('head link[rel~=alternate][hreflang]') if a["hreflang"] in ("en","pt-BR","es","id")]
    if not langs: langs=[("/","en"),("/pt-br/","pt-BR")]
    lang_names={"en":"English","pt-BR":"Português (Brasil)","es":"Español","id":"Bahasa Indonesia"}
    languages=" · ".join(link(u,lang_names[l]) for u,l in langs)
    legal="O WA Folders é uma extensão independente, sem afiliação com o WhatsApp ou a Meta." if pt else "WA Folders is an independent extension by Toolshed. Not affiliated with WhatsApp or Meta."
    f=node(f'<footer class="site-footer"><div class="footer-inner"><div class="footer-grid"><div class="footer-brand">{brand(home)}<p>{"Pastas e lembretes para o WhatsApp Web." if pt else "Folders and follow-ups for WhatsApp Web."}</p>{languages}</div>{group("Produto" if pt else "Product",product)}{group("Comparações" if pt else "Compare",comparisons)}{group("Ajuda" if pt else "Resources",resources)}</div><div class="footer-base"><div class="footer-stores" id="more-ext-heading">{" ".join(map(str,stores))}</div><p>{legal}</p></div></div></footer>')
    if old: old.decompose()
    soup.main.insert_after(f)


def topic(slug):
    groups = [
        ("language",r"voice|audio|áudio|translate|transcri|ligacoes|sound|figurinha|sticker|gif|format|reply-privately|particular|enquete|poll|edit-or|editar|reaction"),
        ("records",r"export|import|pdf|print-|save-|salvar|history|historico|backup|transfer|cloud-storage|storage-full|photos|photo-link|media-suggestions|auto-download"),
        ("find",r"search|searching|pesquis|find-|starred|marcad|messages-one|mensagens-de-uma|old-messages|message-forever|date|keyboard-shortcuts"),
        ("folders",r"folder|pasta|organ|list|label|etiqueta|business|negocio|archive|arquiv|pin-more|unread|nao-lida|promot|promoç|promoco|pedido|follow-up|reply|respondeu|reminder|lembrete|agendar|scheduled|notes|group-admin|work|trabalho"),
        ("devices",r"stuck|loading|carrega|not-working|nao-aparecem|desktop|windows|web-without|computador|computers|dispositiv|linked-device|logged|logg|desconect|qr-|notification|notifica|not-enough|web-database|whatsapp-down|transfer"),
        ("privacy",r"privacy|private|privac|verif|code|restricted|banned|hacked|lock|bloq|senha|tempor|disappear|view-once|visualizacao|fake|malware|safety|safe|silence|mute|silenc|hide|ads-|added-|evitar|number|numero|profile|close-friends|proximos"),
    ]
    return next((g for g,pattern in groups if re.search(pattern,slug)), "groups")


TOPICS = {
    "folders":("Folders and follow-ups","Pastas e acompanhamentos"),"find":("Find a message","Busca e mensagens salvas"),
    "records":("Exports, files and backups","Arquivos, exportação e backup"),"devices":("Devices and connection problems","Dispositivos e conexão"),
    "privacy":("Privacy and account settings","Privacidade e conta"),"language":("Writing, voice and media","Texto, áudio e mídia"),
    "groups":("Groups and everyday chats","Grupos e conversas"),
}
RELATED = {
 "folders":[("/guides/make-folders-in-whatsapp-web/","Make your first folder"),("/compare/","Compare folder tabs and WhatsApp Lists"),("/features/","Explore WA Folders features")],
 "find":[("/guides/search-whatsapp-web-by-date/","Jump to a date in WhatsApp Web"),("/features/older-messages-load-whole-chat/","Load older messages before searching"),("/blog/whatsapp-starred-messages-find/","Find your starred messages")],
 "records":[("/guides/export-whatsapp-web-chat/","Export a chat on WhatsApp Web"),("/blog/find-photo-link-document-whatsapp/","Find a photo, link or document"),("/features/import-phone-chat-export/","Open a phone chat export")],
 "devices":[("/blog/whatsapp-web-stuck-loading-chats/","Troubleshoot the loading screen"),("/blog/whatsapp-web-qr-code-wont-scan/","Fix a QR code that won’t scan"),("/blog/whatsapp-logged-out-chats-gone/","Find chats after a computer logs out")],
 "privacy":[("/blog/whatsapp-web-work-computer-safe/","Use WhatsApp Web on a work computer"),("/blog/whatsapp-verification-code-not-requested/","Handle an unexpected WhatsApp code"),("/blog/whatsapp-web-left-logged-in-hotel-computer/","Sign out of another computer")],
 "language":[("/blog/save-whatsapp-web-chat-photos-voice-notes-documents/","Save a voice note or attachment"),("/blog/whatsapp-web-text-formatting/","Format a message on WhatsApp Web"),("/blog/edit-or-delete-whatsapp-message-web/","Edit or delete a message")],
 "groups":[("/blog/find-important-messages-whatsapp-group/","Find important group messages"),("/blog/whatsapp-group-mentions-replies-filter/","Find mentions and replies in a group"),("/blog/send-message-history-whatsapp-group/","Share history with a new group member")],
}
PT_RELATED = {
 "folders":["como-criar-pastas-no-whatsapp-web","como-saber-quem-nao-respondeu-whatsapp-web","etiquetas-whatsapp-web-sem-business"],
 "find":["como-pesquisar-mensagens-antigas-whatsapp-web","ver-mensagens-de-uma-pessoa-grupo-whatsapp","como-desarquivar-conversa-whatsapp-web"],
 "records":["como-exportar-conversa-whatsapp-web","salvar-fotos-audios-documentos-whatsapp-web","como-pesquisar-mensagens-antigas-whatsapp-web"],
 "devices":["whatsapp-web-nao-carrega","desconectar-whatsapp-web-outro-computador","whatsapp-web-em-dois-computadores"],
 "privacy":["colocar-senha-whatsapp-web","desconectar-whatsapp-web-outro-computador","mensagens-temporarias-whatsapp-web"],
 "language":["formatar-texto-whatsapp-web","editar-ou-apagar-mensagem-whatsapp-web","salvar-fotos-audios-documentos-whatsapp-web"],
 "groups":["responder-em-particular-grupo-whatsapp-web","quem-leu-mensagem-grupo-whatsapp","como-evitar-ser-adicionado-grupos-whatsapp"],
}
EDITORIAL = {
 "share-whatsapp-business-number-team":("/wa-folders-vs-cooby/","Compare Cooby’s team CRM with local folder tabs"),
 "separate-personal-business-chats-whatsapp":("/wa-folders-vs-cooby/","Compare Cooby and WA Folders for work chats"),
 "track-whatsapp-orders-web":("/wa-folders-vs-weka/","Compare Weka and WA Folders for sales follow-ups"),
 "whatsapp-web-follow-up-reminders":("/wa-folders-vs-weka/","Compare Weka’s CRM with local follow-up reminders"),
 "make-folders-in-whatsapp-web":("/wa-folders-vs-wa-folders-pro/","Identify Toolshed’s extension and boulify’s similarly named product"),
 "organize-whatsapp-web-chats":("/wa-folders-vs-wa-folders-pro/","Compare the two WA Folders listings"),
 "whatsapp-web-work-computer-safe":("/llms.txt","Read the WA Folders product and privacy reference"),
 "add-notes-to-whatsapp-web-chats":("/llms.txt","Check the local-storage product reference"),
}


def structure(soup, kind, values):
    for script in soup.select('script[type="application/ld+json"]'):
        data = json.loads(script.string)
        if isinstance(data,dict) and data.get("@type")==kind:
            data.update(values)
            script.string=json.dumps(data,ensure_ascii=False).replace("</","<\\/")
            return
    script=soup.new_tag("script",type="application/ld+json")
    script.string=json.dumps({"@context":"https://schema.org","@type":kind,**values},ensure_ascii=False).replace("</","<\\/")
    soup.head.append(script)


def article(soup,path,pt,updated,root):
    parent=soup.h1.parent
    slug=path.strip("/").split("/")[-1]
    hub=path.rsplit(slug+"/",1)[0]
    home="/pt-br/" if pt else "/"
    trail=[("Início" if pt else "Home",home),("Blog" if "/blog/" in path else "Guides",hub)]
    heading=soup.h1.get_text(" ",strip=True)
    crumbs=node('<nav class="crumbs" aria-label="Breadcrumb">'+" / ".join(link(u,n) for n,u in trail)+"</nav>")
    current=soup.main.select_one(".crumbs")
    if current: current.replace_with(crumbs)
    else: soup.h1.insert_before(crumbs)
    structure(soup,"BreadcrumbList",{"itemListElement":[{"@type":"ListItem","position":i,"name":n,"item":BASE+u} for i,(n,u) in enumerate(trail+[(heading,path)],1)]})
    data={"author":{"@type":"Person","name":"Howard"},"headline":heading,"dateModified":updated}
    structure(soup,"Article",data)
    stamp=date.fromisoformat(updated)
    shown=stamp.strftime("%B %-d, %Y") if not pt else f"{stamp.day} de {('janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro').split()[stamp.month-1]} de {stamp.year}"
    by=node(f'<p class="byline"><strong>{"Por" if pt else "By"} Howard</strong><span>·</span><span>{"Atualizado em" if pt else "Updated"} <time datetime="{updated}">{shown}</time></span></p>')
    old=soup.h1.find_next_sibling("p",class_="meta")
    if old:
        for a in old.select('a[href]'): by.append(a.extract())
        old.replace_with(by)
    else: soup.h1.insert_after(by)
    headings=parent.find_all("h2")
    if len(headings)>=3 and len(parent.get_text(" ",strip=True).split())>=420:
        links=[]
        for i,h in enumerate(headings,1):
            anchor=h.get("id") or f"section-{i}"
            if not h.has_attr("id"):
                h["id"]=anchor
            links.append(link("#"+anchor,h.get_text(" ",strip=True)))
        toc=node('<details class="toc"><summary>'+("Nesta página" if pt else "On this page")+'</summary><ul>'+''.join(f'<li>{a}</li>' for a in links)+'</ul></details>')
        headings[0].insert_before(toc)
    kind=topic(slug)
    if pt:
        related=[]
        for r in PT_RELATED[kind]:
            u="/pt-br/blog/"+r+"/"
            target=root/(u.strip("/"))/"index.html"
            if target.exists(): related.append((u,BeautifulSoup(target.read_text(),"html.parser").h1.get_text(" ",strip=True)))
    else:
        related=([EDITORIAL[slug]] if slug in EDITORIAL else []) + RELATED[kind]
    entries="".join(f'<li>{link(u,n)}</li>' for u,n in related if u!=path)
    parent.append(node('<aside class="related"><h2>'+("Guias relacionados" if pt else "Related guides")+'</h2><ul>'+entries+'</ul></aside>'))
    if not soup.main.select_one(".final"):
        parent.append(node(f'<aside class="endbox"><h2>{"Organize suas conversas no computador" if pt else "Organize your chats on WhatsApp Web"}</h2><p>{"Veja como criar uma pasta, adicionar uma conversa e voltar à lista completa." if pt else "Try a folder with one chat. Switch between its tab and your full inbox as you work."}</p>{link("/pt-br/blog/primeiro-minuto-com-o-wa-folders/" if pt else "/guides/whatsapp-web-folders-first-minute/","Veja o primeiro minuto" if pt else "See the first-minute walkthrough")}</aside>'))


HUBS = {
    "/guides/": ("WhatsApp Web guides for folders, search and export",
        "Use these WhatsApp Web guides to create folders, find old messages by date, export a chat and track a reply. Each guide shows the steps on a computer.",
        "WhatsApp Web guides", "Use these WhatsApp Web guides when you need to sort conversations, find a message by date or check what a chat export contains.",
        [("/guides/make-folders-in-whatsapp-web/", "Make your first folder"), ("/guides/search-whatsapp-web-messages/", "Find old messages"), ("/guides/export-whatsapp-web-chat/", "Save a chat export")]),
    "/blog/": ("WhatsApp Web help for archives, search and chat history",
        "Find WhatsApp Web help for missing archived chats, message history, loading problems and account settings. Browse answers by the task you need to do.",
        "WhatsApp Web help", "Find WhatsApp Web help by task. Start with a missing conversation, a computer that will not load chats, or a new group member who needs the earlier discussion.",
        [("/blog/whatsapp-archived-chats-find-unarchive/", "Find archived chats"), ("/blog/send-message-history-whatsapp-group/", "Share group history"), ("/blog/whatsapp-web-stuck-loading-chats/", "Fix a stuck loading screen")]),
    "/pt-br/blog/": ("Guias do WhatsApp Web em português | WA Folders",
        "Consulte guias do WhatsApp Web para desarquivar conversas, mudar a duração de mensagens temporárias, organizar contatos em pastas e resolver falhas de rede.",
        "Guias do WhatsApp Web em português", "Use os guias do WhatsApp Web para achar uma conversa arquivada, conferir quem espera resposta ou resolver um problema no computador.",
        [("/pt-br/blog/como-desarquivar-conversa-whatsapp-web/", "Desarquivar uma conversa"), ("/pt-br/blog/mensagens-temporarias-whatsapp-web/", "Desativar mensagens temporárias"), ("/pt-br/blog/whatsapp-web-nao-carrega/", "Resolver falhas ao carregar")]),
}


def hub_intro(soup,path):
    title,desc,heading,intro,picks=HUBS[path]
    soup.title.string=title
    for t in soup.select('meta[property="og:title"],meta[name="twitter:title"]'):t["content"]=title
    for t in soup.select('meta[name="description"],meta[property="og:description"],meta[name="twitter:description"]'):t["content"]=desc
    soup.h1.string=heading
    lead=soup.main.select_one(".lead")
    feed=lead.select_one('a[href*="feed"]') if lead else None
    new=node('<p class="lead">'+intro+'</p>')
    if feed:
        new.append(" ");new.append(feed.extract())
    if lead:lead.replace_with(new)
    else:soup.h1.insert_after(new)
    group_title="Por onde começar" if path.startswith("/pt-br/") else "Start here"
    new.insert_after(node('<aside class="hub-picks">'+group(group_title,picks)+'</aside>'))


def hub(soup,pt,path):
    listing=soup.main.select_one(".postlist")
    if not listing:return
    hub_intro(soup,path)
    groups={}
    for row in list(listing.select(":scope > li")):
        a=row.find("a",href=True)
        if a: groups.setdefault(topic(a["href"]),[]).append(row.extract())
    jumps=node('<nav class="topic-links" aria-label="Tópicos"></nav>' if pt else '<nav class="topic-links" aria-label="Topics"></nav>')
    listing.insert_before(jumps)
    for key,(en,br) in TOPICS.items():
        rows=groups.get(key)
        if not rows:continue
        label=br if pt else en
        jumps.append(node(link("#topic-"+key,label)))
        section=node(f'<section class="library-group"><h2 id="topic-{key}">{label}</h2><ul class="postlist"></ul></section>')
        section.ul.extend(rows)
        listing.insert_before(section)
    listing.decompose()


def render_page(raw,path,root,updated="2026-11-30"):
    if CSS in raw or path.startswith("/google") or path=="/agent.html":
        return raw
    pt=path.startswith("/pt-br/")
    # Exact snippet and byte-sensitive checkout controls survive HTML normalization.
    frozen={}
    pattern=r'<script\b(?![^>]*application/ld\+json)[^>]*>[\s\S]*?</script>'
    if path in ("/pro/","/pt-br/pro/"):
        pattern+=r'|<button\b[^>]*id="go"[^>]*>[\s\S]*?</button>'
    def freeze(match):
        key=f"raw-slot-{len(frozen)}"; frozen[key]=match.group()
        return f'<span data-raw-slot="{key}"></span>'
    # Preserve script position, including head scripts, with a neutral placeholder.
    soup=BeautifulSoup(re.sub(pattern,freeze,raw,flags=re.I),"html.parser")
    oldheader=soup.header
    original=oldheader.select_one('a[href*="hahfpdlfieloofgjhanljbbnakinfhil"]') if oldheader else None
    if original is None:
        original=soup.select_one('a[href*="chromewebstore.google.com"][href*="hahfpdlfieloofgjhanljbbnakinfhil"]')
    if not soup.main:
        main=soup.new_tag("main")
        for child in list(soup.body.contents):
            if getattr(child,"name",None)=="footer" or (isinstance(child,Tag) and child.has_attr("data-raw-slot")):continue
            main.append(child.extract())
        soup.body.insert(0,main)
    for style in soup.find_all("style"): style.decompose()
    soup.head.append(soup.new_tag("link",rel="stylesheet",href=CSS))
    theme=soup.select_one('meta[name="theme-color"]')
    if theme:theme["content"]="#fbfcf9"
    if not soup.select_one('meta[name="viewport"]'):
        soup.head.append(soup.new_tag("meta",attrs={"name":"viewport","content":"width=device-width,initial-scale=1"}))
    switch=soup.select_one("header #other")
    previous_switch=dict(switch.attrs) if switch else {}
    navigation(soup,path,pt,original)
    footer(soup,pt)
    if previous_switch:
        destination=urljoin(BASE+path,previous_switch["href"])
        for anchor in soup.select(".footer-brand a[href]"):
            if urljoin(BASE+path,anchor["href"])==destination:
                anchor.attrs.update(previous_switch)
                break
    classes=["home" if path in ("/","/pt-br/") else "inner"]
    if path=="/privacy.html" and soup.body.find("nav",recursive=False):soup.body.find("nav",recursive=False).decompose()
    if path in ("/features/","/pt-br/recursos/"): classes.append("catalog")
    if path in ("/blog/","/guides/","/pt-br/blog/"):
        classes.append("library");hub(soup,pt,path)
    elif re.fullmatch(r"/(?:pt-br/blog|blog|guides)/[^/]+/",path):
        article(soup,path,pt,updated,root)
    if "/compare/" in path or "/comparar/" in path or path.startswith("/wa-folders-vs-"):classes.append("comparison")
    if path.endswith("/pro/"):classes.append("pricing-page")
    soup.body["class"]=classes
    for table in soup.select("main table"):
        if not table.find_parent(class_="table-scroll"):table.wrap(soup.new_tag("div",attrs={"class":"table-scroll"}))
        wrapper=table.find_parent(class_="table-scroll")
        heading=table.find_previous(["h2","h1"])
        wrapper.attrs.update({"tabindex":"0","role":"region","aria-label":heading.get_text(" ",strip=True) if heading else "Table"})
        for th in table.find_all("th"):
            if not th.has_attr("scope"):th["scope"]="col" if th.parent==table.find("tr") else "row"
    for img in soup.find_all("img"):
        img.attrs.setdefault("alt","")
        src=urlsplit(urljoin(BASE+path,img.get("src","")))
        if src.netloc=="wafolders.com" and (root/unquote(src.path.lstrip("/"))).is_file():
            with Image.open(root/unquote(src.path.lstrip("/"))) as pic:w,h=pic.size
            if not (img.get("width") and img.get("height")):img["width"],img["height"]=str(w),str(h)
        if img.find_parent("main") and not img.has_attr("fetchpriority"):img["loading"]="lazy"
    out=str(soup)
    for key,value in frozen.items():
        out=out.replace(f'<span data-raw-slot="{key}"></span>',value)
    return out


def run(root):
    for p in sorted(root.rglob("*.html")):
        relative=p.relative_to(root)
        if any(part.startswith(".") for part in relative.parts):continue
        path="/"+str(relative).removesuffix("index.html")
        raw=p.read_text()
        changed=render_page(raw,path,root)
        if changed!=raw:p.write_text(changed)


def source_hash(meta):
    """Ignore front-matter key order while detecting changes to all rendered inputs."""
    return hashlib.sha256(json.dumps(meta, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def decorate_post(raw, previous, path, site, meta):
    """Preserve language relationships maintained in the static site."""
    soup=BeautifulSoup(raw,"html.parser")
    if previous:
        alts=previous.select("head link[hreflang]")
        if alts:
            for alternate in soup.select("head link[hreflang]"):alternate.decompose()
            soup.head.extend(node(str(a)) for a in alts)
    stamp=soup.new_tag("meta",attrs={"name":"wa-source-revision","content":source_hash(meta)})
    soup.head.append(stamp)
    rendered=render_page(str(soup),path,site,meta.get("updated",meta["date"]))
    analytics=r'<script\b(?=[^>]*data-goatcounter=)[^>]*>\s*</script>'
    original=re.search(analytics,raw)
    if original:rendered=re.sub(analytics,lambda _:original[0],rendered)
    return rendered


def published_metadata(site, rendered):
    """Include hand-edited posts which have no marketing/blog/posts Markdown source."""
    found={}
    files=set((site/"blog").glob("*/index.html")) | set(rendered)
    for file in sorted(files):
        soup=BeautifulSoup(rendered[file] if file in rendered else file.read_text(),"html.parser")
        if not soup.h1:continue
        ld=[json.loads(t.string) for t in soup.select('script[type="application/ld+json"]')]
        art=next((item for item in ld if isinstance(item,dict) and item.get("@type") in ("Article","BlogPosting")),{})
        desc=soup.select_one('meta[name="description"]')
        published=art.get("datePublished") or art.get("dateModified")
        if published and desc:
            found[file.parent.name]={"slug":file.parent.name,"title":soup.h1.get_text(" ",strip=True),
                                     "description":desc["content"],"date":published[:10]}
    return sorted(found.values(),key=lambda m:(m["date"],m["slug"]),reverse=True)


def update_sitemap(site, existing, generated, changed):
    """Retain standalone URLs, alternates and dates of untouched pages."""
    def loc(block):return re.search(r"<loc>([^<]+)</loc>",block)[1]
    def blocks(xml):return {loc(b):b for b in re.findall(r"<url>.*?</url>",xml,re.S)}
    current=blocks(existing)
    result=existing
    for url,candidate in blocks(generated).items():
        if url in current:
            if url in changed:
                new=re.sub(r"<lastmod>[^<]*</lastmod>","<lastmod>"+changed[url]+"</lastmod>",current[url])
                result=result.replace(current[url],new)
        else:
            file=site/urlsplit(url).path.strip("/")/"index.html"
            if not file.is_file():continue
            meta=BeautifulSoup(file.read_text(),"html.parser").select_one('meta[name="robots"]')
            if meta and "noindex" in meta.get("content","").lower():continue
            result=result.replace("</urlset>",candidate+"\n</urlset>")
    return result


def write_atomic(file,contents):
    from tempfile import NamedTemporaryFile
    with NamedTemporaryFile("w",dir=file.parent,encoding="utf-8",delete=False) as out:
        temp=Path(out.name)
        try:
            out.write(contents)
            out.flush()
            temp.chmod(file.stat().st_mode & 0o777 if file.exists() else 0o644)
            temp.replace(file)
        finally:
            temp.unlink(missing_ok=True)


def publish(args):
    import sitelib
    meta=sitelib.parse_post(args.post)
    site=args.site.resolve()
    posts=Path(__file__).resolve().parent/"posts"
    dest=posts/(meta["date"]+"-"+meta["slug"]+".md")
    if args.post.resolve()!=dest:shutil.copyfile(args.post,dest)
    ordered=[sitelib.parse_post(str(source)) for source in sorted(posts.glob("*.md"))]
    ordered.sort(key=lambda post:post["date"],reverse=True)
    prepared={}
    changed={}
    for post in ordered:
        path="/blog/"+post["slug"]+"/"
        file=site/path.strip("/")/"index.html"
        if file in prepared:raise SystemExit("duplicate slug "+post["slug"])
        raw=file.read_text() if file.exists() else ""
        previous=BeautifulSoup(raw,"html.parser") if raw else None
        stamp=previous.select_one('meta[name="wa-source-revision"]') if previous else None
        if stamp and stamp.get("content")==source_hash(post):
            prepared[file]=raw
        else:
            prepared[file]=decorate_post(sitelib.render_post(post),previous,path,site,post)
            changed[BASE+path]=post.get("updated",post["date"])
    index=site/"blog/index.html"
    prepared[index]=render_page(sitelib.render_index(published_metadata(site,prepared)),"/blog/",site)
    if not index.exists() or prepared[index]!=index.read_text():
        changed[BASE+"/blog/"]=date.today().isoformat()
    prepared[site/"blog/feed.xml"]=sitelib.render_rss(ordered)
    # Generate HTML in memory first so an invalid source cannot truncate a published article.
    for file,contents in prepared.items():
        if file.exists() and contents==file.read_text():continue
        file.parent.mkdir(parents=True,exist_ok=True)
        write_atomic(file,contents)
    sitemap=site/"sitemap.xml"
    existing=sitemap.read_text() if sitemap.exists() else ""
    generated=sitelib.scan_sitemap(str(site))
    write_atomic(sitemap,update_sitemap(site,existing,generated,changed) if existing else generated)
    url=f"{sitelib.BASE}/blog/{meta['slug']}/"
    print("rendered",url)
    if args.dry_run:return
    def git(*cmd,check=True):return subprocess.run(["git","-C",str(site),*cmd],check=check)
    git("add","blog","sitemap.xml")
    if git("diff","--cached","--quiet",check=False).returncode==0:
        print("nothing changed");return
    git("commit","-m",f"Blog: {meta['title']}")
    if not args.no_push:
        git("push","origin","HEAD:main")
        print("pushed; live in ~1 min:",url)
        sys.path.insert(0,"/workspace/seo-system/tools")
        import indexnow_ping
        if not indexnow_ping.ping([url,f"{sitelib.BASE}/blog/",f"{sitelib.BASE}/sitemap.xml"]):
            print("WARNING: IndexNow ping failed; rerun: python3 /workspace/seo-system/tools/indexnow_ping.py",url)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("post",type=Path)
    parser.add_argument("--site",type=Path,default=Path("/workspace/wa-folders/site-pages"))
    parser.add_argument("--no-push",action="store_true")
    parser.add_argument("--dry-run",action="store_true")
    publish(parser.parse_args())
