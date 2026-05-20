# Inline code highlighting (no CDN)

Single-file rule means no Prism.js / highlight.js. Use a small inline tokenizer.

## CSS (insert into `<style>`)

```css
/* ─── Code syntax highlighting (paper-tone) ─── */
.tok-keyword  { color: #a05050; font-weight: 600; }   /* if / elif / def / return / for / lambda / import */
.tok-builtin  { color: #6f7a5a; }                      /* sum / len / range / print / isinstance */
.tok-string   { color: #7a6420; }
.tok-number   { color: #5a7a8c; }
.tok-comment  { color: #909090; font-style: italic; }
.tok-func     { color: #3a5a72; }                      /* function call names */
.tok-op       { color: #b88a4a; }                      /* * - + = / etc */
.tok-punct    { color: #4a4a4a; }
.tok-attr     { color: #5a7a8c; }                      /* .mean / .sum / .detach */

html.dark .tok-keyword { color: #d88080; }
html.dark .tok-builtin { color: #a8b88a; }
html.dark .tok-string  { color: #d8b870; }
html.dark .tok-number  { color: #8ab0c8; }
html.dark .tok-comment { color: #707070; }
html.dark .tok-func    { color: #8ab0c8; }
html.dark .tok-op      { color: #d8a878; }
html.dark .tok-attr    { color: #8ab0c8; }

/* lang label in top-right of code block */
pre.with-lang { position: relative; }
pre.with-lang::before {
  content: attr(data-lang);
  position: absolute; top: 6px; right: 44px;
  font-family: ui-monospace, Menlo, monospace;
  font-size: 9.5px; letter-spacing: 0.12em;
  color: var(--ink-faint); text-transform: uppercase;
  background: transparent; padding: 2px 6px;
  border: 1px solid var(--rule); border-radius: 2px;
}
```

## HTML markup

```html
<pre class="with-lang" data-lang="python"><code class="language-python">if full_vocab_kl:
    # comment here
    kl_t = (stu_probs * (stu_log_probs - tea_log_probs)).sum(dim=-1)
    loss = kl_t.mean()</code></pre>
```

## JS tokenizer (insert before `</body>`)

```html
<script>
(function() {
  const KW = new Set(['if','elif','else','for','while','def','class','return','yield','lambda','import','from','as','with','try','except','finally','raise','pass','break','continue','in','not','and','or','is','None','True','False','async','await','global','nonlocal']);
  const BUILTIN = new Set(['print','len','range','sum','min','max','abs','enumerate','zip','map','filter','isinstance','hasattr','getattr','setattr','int','float','str','list','dict','tuple','set','bool','type','open','iter','next']);

  function esc(s) {
    return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
  }

  function tokenizePython(src) {
    let out = '', i = 0;
    while (i < src.length) {
      const c = src[i];
      // comment
      if (c === '#') {
        const j = src.indexOf('\n', i);
        const end = j === -1 ? src.length : j;
        out += '<span class="tok-comment">' + esc(src.slice(i, end)) + '</span>';
        i = end;
        continue;
      }
      // string (triple or single)
      if (c === '"' || c === "'") {
        const q = c;
        const triple = src.slice(i, i+3) === q+q+q;
        const close = triple ? q+q+q : q;
        let j = i + close.length;
        while (j < src.length) {
          if (src[j] === '\\') { j += 2; continue; }
          if (src.slice(j, j+close.length) === close) { j += close.length; break; }
          j++;
        }
        out += '<span class="tok-string">' + esc(src.slice(i, j)) + '</span>';
        i = j;
        continue;
      }
      // number
      if (/[0-9]/.test(c) && (i === 0 || !/[A-Za-z_]/.test(src[i-1]))) {
        let j = i;
        while (j < src.length && /[0-9._xXeE+\-]/.test(src[j])) j++;
        out += '<span class="tok-number">' + esc(src.slice(i, j)) + '</span>';
        i = j;
        continue;
      }
      // identifier
      if (/[A-Za-z_]/.test(c)) {
        let j = i;
        while (j < src.length && /[A-Za-z0-9_]/.test(src[j])) j++;
        const word = src.slice(i, j);
        const prev = src[i-1];
        const next = src[j];
        let cls = null;
        if (KW.has(word)) cls = 'tok-keyword';
        else if (BUILTIN.has(word)) cls = 'tok-builtin';
        else if (prev === '.') cls = 'tok-attr';
        else if (next === '(') cls = 'tok-func';
        if (cls) out += '<span class="' + cls + '">' + esc(word) + '</span>';
        else out += esc(word);
        i = j;
        continue;
      }
      // operators
      if ('+-*/%=<>!&|^~'.includes(c)) {
        out += '<span class="tok-op">' + esc(c) + '</span>';
        i++;
        continue;
      }
      // punctuation
      if (',;:()[]{}'.includes(c)) {
        out += '<span class="tok-punct">' + esc(c) + '</span>';
        i++;
        continue;
      }
      out += esc(c);
      i++;
    }
    return out;
  }

  document.querySelectorAll('pre code.language-python').forEach(el => {
    el.innerHTML = tokenizePython(el.textContent);
  });
})();
</script>
```

## When to apply

- Always when code block ≥ 6 lines or ≥ 1 of: nested calls, dict/list comprehension, method chains
- Always for code that the reader is meant to study (e.g. "this is the actual implementation")
- Skip for one-liners or pseudo-code

## Extending to other languages

Add a sibling tokenizer (e.g. `tokenizeJS`) keyed on `code.language-js`. Keep the same `tok-*` class names so dark mode and palette stay consistent.
