/* Opt-in email signup for WA Folders, ConvoShelf and Typed & Kept.
   Posts only what the visitor types (their email) plus page context to Kit's public form endpoint.
   Nothing is sent until the visitor presses the button. No cookies, no storage. */
(function () {
  var FORM_ID = "10279348";
  var ENDPOINT = "https://app.kit.com/forms/" + FORM_ID + "/subscriptions";
  var TAGS = {
    wa: 26993010, cs: 26993011, tk: 26993012,
    website: 26993013, extension: 26993014,
    mag_wa: 26993016, mag_cs: 26993017, mag_tk: 26993018,
    ptbr: 26993019
  };
  var P = {
    wa: { name: "WA Folders", magnet: "wa-morning-digest", support: "toolshed+wafolders@mail.grokbot.com", privacy: "https://wafolders.com/privacy.html" },
    cs: { name: "ConvoShelf", magnet: "cs-ai-chat-checklist", support: "toolshed+convoshelf@mail.grokbot.com", privacy: "https://convoshelf.com/privacy.html" },
    tk: { name: "Typed & Kept", magnet: "tk-form-recovery-cheat-sheet", support: "toolshed+typedandkept@mail.grokbot.com", privacy: "https://typedandkept.app/privacy.html" }
  };
  var T = {
    en: {
      label: "Email",
      consent: function (p) { return "By signing up you agree to get the free guide and occasional emails about WA Folders, ConvoShelf and Typed & Kept (updates, tips, new features). One click unsubscribes. We never sell or share your address."; },
      privacy: "Privacy policy",
      sending: "Sending\u2026",
      ok: "Done. Check your inbox for your free guide (look in Promotions or Spam if it isn't there in a few minutes).",
      check: "Almost done: please complete the quick check below.",
      invalid: "Please enter a valid email address.",
      fail: function (p) { return "Something went wrong. Please try again, or email " + p.support + "."; }
    },
    "pt-BR": {
      label: "E-mail",
      consent: function (p) { return "Ao se inscrever, voc\u00ea aceita receber o guia gr\u00e1tis e e-mails ocasionais sobre WA Folders, ConvoShelf e Typed & Kept (novidades, dicas e recursos). Cancele com um clique. Nunca vendemos nem compartilhamos seu endere\u00e7o."; },
      privacy: "Pol\u00edtica de privacidade",
      sending: "Enviando\u2026",
      ok: "Pronto. Veja sua caixa de entrada para o guia gr\u00e1tis (confira Promo\u00e7\u00f5es ou Spam se n\u00e3o chegar em alguns minutos).",
      check: "Quase l\u00e1: conclua a verifica\u00e7\u00e3o r\u00e1pida abaixo.",
      invalid: "Digite um endere\u00e7o de e-mail v\u00e1lido.",
      fail: function (p) { return "N\u00e3o deu certo. Tente de novo, ou escreva para " + p.support + "."; }
    }
  };

  function clean(s, n) { return String(s || "").replace(/[^A-Za-z0-9._\/-]/g, "").slice(0, n || 64); }
  function validEmail(v) { v = (v || "").trim(); return v.length > 3 && v.length <= 254 && /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v); }

  function context(product, sourceAttr, lang) {
    var q = new URLSearchParams(location.search);
    var src = clean(q.get("src"), 40);              // e.g. ext-welcome, ext-thanks, ext-options
    var fromExt = /^ext-/.test(src);
    var source = fromExt ? src : ("site-" + clean(sourceAttr || location.pathname.replace(/\/+$/, "") || "home", 50));
    var tags = [TAGS[product], fromExt ? TAGS.extension : TAGS.website, TAGS["mag_" + product]];
    if (lang === "pt-BR") tags.push(TAGS.ptbr);
    return { source: source, tags: tags };
  }

  function body(email, product, sourceAttr, lang, consentText) {
    var c = context(product, sourceAttr, lang);
    var parts = [
      ["email_address", email.trim()],
      ["fields[product]", P[product].name],
      ["fields[signup_source]", c.source],
      ["fields[lead_magnet]", P[product].magnet],
      ["fields[language]", lang],
      ["fields[consent_text]", consentText.slice(0, 250)]
    ];
    c.tags.forEach(function (t) { parts.push(["tags[]", String(t)]); });
    return parts.map(function (kv) { return encodeURIComponent(kv[0]) + "=" + encodeURIComponent(kv[1]); }).join("&");
  }

  function submit(form, emailInput, statusEl, product, sourceAttr, lang, honey) {
    var t = T[lang] || T.en, p = P[product];
    var email = emailInput.value || "";
    if (honey && honey.value) { statusEl.textContent = t.ok; return; }
    if (!validEmail(email)) { statusEl.textContent = t.invalid; statusEl.className = "status err"; emailInput.focus(); return; }
    var btn = form.querySelector('button[type="submit"]');
    if (btn) btn.disabled = true;
    statusEl.className = "status"; statusEl.textContent = t.sending;
    fetch(ENDPOINT, {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded", "Accept": "application/json" },
      body: body(email, product, sourceAttr, lang, t.consent(p))
    }).then(function (r) { return r.json().catch(function () { return {}; }); })
      .then(function (d) {
        if (d && d.status === "quarantined" && d.url && /^https:\/\/app\.kit\.com\//.test(d.url)) {
          statusEl.className = "status"; statusEl.textContent = t.check;
          var f = document.createElement("iframe");
          f.src = d.url; f.title = "Security check"; f.className = "kit-guard";
          f.style.cssText = "width:100%;max-width:420px;height:520px;border:0;display:block;margin-top:.5rem";
          statusEl.parentNode.insertBefore(f, statusEl.nextSibling);
          window.addEventListener("message", function (ev) {
            if (ev.origin === "https://app.kit.com" && ev.data && ev.data.name === "ckjs:guard:size" && ev.data.height) f.style.height = Math.min(ev.data.height + 20, 600) + "px";
          });
        } else if (d && (d.status === "success" || d.status === "ok")) {
          statusEl.className = "status ok"; statusEl.textContent = t.ok; emailInput.value = "";
          try { if (window.goatcounter && window.goatcounter.count) window.goatcounter.count({ path: "signup-" + product + "-" + context(product, sourceAttr, lang).source, event: true }); } catch (e) {}
        } else {
          statusEl.className = "status err"; statusEl.textContent = t.fail(p);
        }
      })
      .catch(function () { statusEl.className = "status err"; statusEl.textContent = t.fail(p); })
      .then(function () { if (btn) btn.disabled = false; });
  }

  // Render <div class="kit-signup" data-product="wa|cs|tk" data-source="home" data-lang="en" data-button="..."></div>
  function render(box) {
    var product = box.getAttribute("data-product");
    if (!P[product]) return;
    var lang = box.getAttribute("data-lang") || (document.documentElement.lang === "pt-BR" ? "pt-BR" : "en");
    var t = T[lang] || T.en, p = P[product];
    var id = "ks-" + Math.random().toString(36).slice(2, 8);
    var form = document.createElement("form");
    form.className = "kit-signup-form"; form.noValidate = true;
    form.action = ENDPOINT; form.method = "post";
    form.innerHTML =
      '<label class="ks-label" for="' + id + '">' + t.label + '</label>' +
      '<div class="ks-row"><input id="' + id + '" type="email" name="email_address" autocomplete="email" inputmode="email" maxlength="254" required placeholder="you@example.com" spellcheck="false" autocapitalize="off">' +
      '<button type="submit"></button></div>' +
      '<div class="ks-hp" aria-hidden="true"><label>Leave blank<input type="text" name="website" tabindex="-1" autocomplete="off"></label></div>';
    form.querySelector("button").textContent = box.getAttribute("data-button") || "Send me the free guide";
    var consent = document.createElement("p");
    consent.className = "ks-consent";
    consent.textContent = t.consent(p) + " ";
    var a = document.createElement("a"); a.href = p.privacy; a.textContent = t.privacy + "."; consent.appendChild(a);
    var status = document.createElement("p"); status.className = "status"; status.setAttribute("role", "status"); status.setAttribute("aria-live", "polite");
    box.appendChild(form); box.appendChild(consent); box.appendChild(status);
    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      submit(form, form.querySelector('input[type="email"]'), status, product, box.getAttribute("data-source"), lang, form.querySelector('input[name="website"]'));
    });
  }

  // Legacy WA Folders home forms (form.js-signup) now go to the same list.
  function enhanceLegacy(form) {
    var lang = form.getAttribute("data-lang") || "en";
    var t = T[lang] || T.en;
    var status = form.parentElement.querySelector(".status") || (function () { var s = document.createElement("p"); s.className = "status"; form.parentElement.appendChild(s); return s; })();
    var consent = document.createElement("p"); consent.className = "ks-consent"; consent.textContent = t.consent(P.wa) + " ";
    var a = document.createElement("a"); a.href = P.wa.privacy; a.textContent = t.privacy + "."; consent.appendChild(a);
    form.parentNode.insertBefore(consent, form.nextSibling);
    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      submit(form, form.querySelector('input[name="email"]'), status, "wa", form.getAttribute("data-source") || "home", lang, form.querySelector('input[name="website"]'));
    });
  }

  function styles() {
    if (document.getElementById("ks-style")) return;
    var st = document.createElement("style"); st.id = "ks-style";
    st.textContent = ".kit-signup{max-width:40rem}.kit-signup .ks-label{display:block;font-weight:600;margin:0 0 .3rem}" +
      ".kit-signup .ks-row{display:flex;gap:.5rem;flex-wrap:wrap}.kit-signup input[type=email]{flex:1 1 15rem;min-width:0;padding:.65rem .75rem;font:inherit;border:1px solid #8a9a92;border-radius:8px;background:#fff;color:#111}" +
      ".kit-signup button{padding:.65rem 1.1rem;font:inherit;font-weight:700;border:0;border-radius:8px;background:#0b6b4f;color:#fff;cursor:pointer}.kit-signup button:disabled{opacity:.6}" +
      ".kit-signup .ks-hp{position:absolute!important;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}" +
      ".ks-consent{font-size:.85rem;line-height:1.45;opacity:.85;margin:.5rem 0 0;max-width:40rem}.kit-signup .status,.signup .status{margin:.4rem 0 0;font-size:.92rem}.status.err{color:#a3261b}.status.ok{color:#0b6b4f;font-weight:600}";
    document.head.appendChild(st);
  }

  function init() {
    styles();
    var boxes = document.querySelectorAll(".kit-signup[data-product]");
    for (var i = 0; i < boxes.length; i++) render(boxes[i]);
    var legacy = document.querySelectorAll("form.js-signup");
    for (var j = 0; j < legacy.length; j++) enhanceLegacy(legacy[j]);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
