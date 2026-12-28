/* PinchKB — client-side image compressor + scenario spec checker (no upload) */
(function () {
  var zone = document.getElementById('drop');
  var fileInput = document.getElementById('file');
  var targetInput = document.getElementById('target');
  var goBtn = document.getElementById('go');
  var results = document.getElementById('results');
  var scenarioSel = document.getElementById('scenario');
  var specInfo = document.getElementById('specinfo');
  var toolSection = document.querySelector('.tool');
  var defaultScenario = toolSection ? (toolSection.getAttribute('data-scenario') || '') : '';
  var files = [];
  var specs = null, specById = {};

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) {
      return c === '&' ? '&amp;' : c === '<' ? '&lt;' : c === '>' ? '&gt;' : '&quot;';
    });
  }

  function fmt(n) {
    return n >= 1048576 ? (n / 1048576).toFixed(2) + ' MB' : Math.max(1, Math.round(n / 1024)) + ' KB';
  }

  function loadImage(file) {
    return new Promise(function (resolve, reject) {
      var url = URL.createObjectURL(file);
      var img = new Image();
      img.onload = function () { URL.revokeObjectURL(url); resolve(img); };
      img.onerror = function () { URL.revokeObjectURL(url); reject(new Error('Cannot decode this image (support: JPG, PNG, WebP, AVIF)')); };
      img.src = url;
    });
  }

  function toBlob(canvas, q) {
    return new Promise(function (r) { canvas.toBlob(r, 'image/jpeg', q); });
  }

  // MozJPEG (WASM) encoder: lazy-loaded, falls back to Canvas if unavailable
  var wasmPromise = null;
  function getWasmEncoder() {
    if (!wasmPromise) {
      wasmPromise = import(new URL('jsquash/encode.js', document.baseURI).href)
        .then(function (m) { return m.default; })
        .catch(function () { return null; });
    }
    return wasmPromise;
  }

  /* ---------------- scenario spec library ---------------- */

  function kbText(s) {
    if (!s) return '';
    if (s.kb_min && s.kb_max) return s.kb_min + '\u2013' + s.kb_max + ' KB';
    if (s.kb_max) return '\u2264 ' + s.kb_max + ' KB';
    if (s.kb_min) return '\u2265 ' + s.kb_min + ' KB';
    return '';
  }

  function reqShort(s) {
    var out = [];
    if (s.format) out.push(s.format);
    var r = kbText(s); if (r) out.push(r);
    if (typeof s.width_px === 'number' && typeof s.height_px === 'number') out.push(s.width_px + '\u00d7' + s.height_px + ' px');
    else if (Array.isArray(s.width_px)) out.push('\u2265 ' + s.width_px[0] + ' px');
    return out.join(' \u00b7 ');
  }

  function reqLong(s) {
    var out = [reqShort(s)];
    if (s.size_cm) out.push(s.size_cm);
    if (s.dpi) out.push(s.dpi + ' DPI');
    return out.filter(Boolean).join(' \u00b7 ');
  }

  function renderSpecInfo(s) {
    if (!specInfo) return;
    if (!s) { specInfo.innerHTML = ''; specInfo.style.display = 'none'; return; }
    specInfo.style.display = '';
    var h = '<strong>' + esc(s.title) + '</strong><br>' + esc(reqLong(s));
    if (s.notes) h += '<br>' + esc(s.notes);
    h += '<br><small>Source: ' + esc(s.source || '') + ' \u00b7 checked ' + esc(s.checked || '') +
      ' \u00b7 ' + esc((specs && specs.meta && specs.meta.disclaimer) || '') + '</small>';
    specInfo.innerHTML = h;
  }

  function applyScenario(id, manual) {
    var s = specById[id] || null;
    if (s && s.kb_max) {
      var cur = parseInt(targetInput.value, 10);
      var inRange = cur && (!s.kb_min || cur >= s.kb_min) && cur <= s.kb_max;
      if (manual || !inRange) targetInput.value = s.kb_max;
    }
    renderSpecInfo(s);
  }

  function populateScenarios(list) {
    if (!scenarioSel) return;
    var groups = [
      ['IN', 'India \u2014 exam, ID & passport uploads'],
      ['US', 'United States \u2014 visa'],
      ['CN', 'China \u2014 business & academic documents'],
      ['*', 'Other']
    ];
    groups.forEach(function (g) {
      var items = list.filter(function (s) { return s.country === g[0]; });
      if (!items.length) return;
      var og = document.createElement('optgroup');
      og.label = g[1];
      items.forEach(function (s) {
        var o = document.createElement('option');
        o.value = s.id;
        o.textContent = s.title + (kbText(s) ? ' \u2014 ' + kbText(s) : '');
        og.appendChild(o);
      });
      scenarioSel.appendChild(og);
    });
  }

  function initSpecs() {
    if (!scenarioSel) return;
    fetch('specs.json').then(function (r) { return r.ok ? r.json() : null; }).then(function (d) {
      if (!d || !d.scenarios) return;
      specs = d;
      d.scenarios.forEach(function (s) { specById[s.id] = s; });
      populateScenarios(d.scenarios);
      if (defaultScenario && specById[defaultScenario]) {
        scenarioSel.value = defaultScenario;
        applyScenario(defaultScenario, false);
      }
    }).catch(function () {});
  }

  /* ---------------- geometry & encoding ---------------- */

  function planDims(spec, nw, nh) {
    if (!spec) return null;
    var W = spec.width_px, H = spec.height_px;
    if (W == null || H == null) return null;
    if (typeof W === 'number' && typeof H === 'number') return { w: W, h: H };
    var ws = [].concat(W), hs = [].concat(H);
    var wmin = Math.min.apply(null, ws), wmax = Math.max.apply(null, ws);
    var hmin = Math.min.apply(null, hs), hmax = Math.max.apply(null, hs);
    if (wmin === hmin && wmax === hmax) {
      var side = Math.min(Math.max(Math.min(nw, nh), wmin), wmax);
      return { w: side, h: side };
    }
    return { w: wmin, h: hmin };
  }

  // cover-crop the image into a W x H canvas (bias 0..1 controls which vertical part survives)
  function drawTo(W, H, img, nw, nh, bias) {
    var c = document.createElement('canvas');
    c.width = W; c.height = H;
    var ctx = c.getContext('2d');
    ctx.fillStyle = '#ffffff';
    ctx.fillRect(0, 0, W, H);
    var scale = Math.max(W / nw, H / nh);
    var sw = Math.min(nw, W / scale), sh = Math.min(nh, H / scale);
    var sx = (nw - sw) / 2;
    var sy = (nh - sh) * (bias == null ? 0.5 : bias);
    ctx.drawImage(img, sx, sy, sw, sh, 0, 0, W, H);
    return { canvas: c, w: W, h: H };
  }

  async function encodeCanvas(c, targetBytes, wasm) {
    if (wasm) {
      var data = c.getContext('2d').getImageData(0, 0, c.width, c.height);
      var lo = 12, hi = 95, best = null;
      for (var i = 0; i < 6; i++) {
        var q = Math.round((lo + hi) / 2);
        var buf = await wasm(data, { quality: q });
        if (buf.byteLength <= targetBytes) { best = buf; lo = q; } else { hi = q; }
      }
      if (best) return { buf: best, engine: 'mozjpeg' };
    } else {
      var lo2 = 0.02, hi2 = 0.92, best2 = null;
      for (var j = 0; j < 9; j++) {
        var q2 = (lo2 + hi2) / 2;
        var b = await toBlob(c, q2);
        if (!b) break;
        if (b.size <= targetBytes) { best2 = b; lo2 = q2; } else { hi2 = q2; }
      }
      if (best2) return { buf: best2, engine: 'canvas' };
    }
    return null;
  }

  function comSegment(payloadLen) {
    var seg = new Uint8Array(4 + payloadLen);
    seg[0] = 0xFF; seg[1] = 0xFE;
    var len = payloadLen + 2;
    seg[2] = (len >> 8) & 0xFF; seg[3] = len & 0xFF;
    for (var i = 4; i < seg.length; i++) seg[i] = 0x20;
    return seg;
  }

  // Pad a JPEG up to minBytes with COM segments (image data unchanged)
  async function padJpeg(src, minBytes) {
    var u8 = src instanceof Blob ? new Uint8Array(await src.arrayBuffer()) : new Uint8Array(src);
    if (u8.length >= minBytes) return new Blob([u8], { type: 'image/jpeg' });
    var isJpeg = u8.length > 4 && u8[u8.length - 2] === 0xFF && u8[u8.length - 1] === 0xD9;
    var need = minBytes - u8.length;
    if (!isJpeg) {
      return new Blob([u8, new Uint8Array(need)], { type: 'image/jpeg' });
    }
    var parts = [u8.slice(0, u8.length - 2)];
    var added = 0;
    while (added < need) {
      var payload = Math.min(65521, Math.max(0, need - added - 4));
      var seg = comSegment(payload);
      parts.push(seg);
      added += seg.length;
    }
    parts.push(u8.slice(u8.length - 2));
    return new Blob(parts, { type: 'image/jpeg' });
  }

  async function finish(enc, w, h, spec, kminBytes) {
    var isBlob = enc.buf instanceof Blob;
    var size = isBlob ? enc.buf.size : enc.buf.byteLength;
    var out = { engine: enc.engine, width: w, height: h, original: false, padded: 0, size: size };
    if (kminBytes && size < kminBytes) {
      var pb = await padJpeg(enc.buf, kminBytes);
      out.blob = pb; out.size = pb.size; out.padded = pb.size - size;
    } else {
      out.blob = isBlob ? enc.buf : new Blob([enc.buf], { type: 'image/jpeg' });
    }
    return out;
  }

  async function compress(file, targetKB, spec) {
    var targetBytes = targetKB * 1024;
    var img = await loadImage(file);
    var nw = img.naturalWidth, nh = img.naturalHeight;
    var dims = planDims(spec, nw, nh);
    var kminB = spec && spec.kb_min ? spec.kb_min * 1024 : 0;
    var kmaxB = spec && spec.kb_max ? spec.kb_max * 1024 : Infinity;

    if (spec) {
      var fitsKb = file.size >= kminB && file.size <= kmaxB;
      var fitsDims = dims ? (nw === dims.w && nh === dims.h) : true;
      if (fitsKb && fitsDims && /jpe?g/i.test(file.type)) {
        return { blob: file, original: true, width: nw, height: nh, size: file.size, padded: 0 };
      }
    } else if (file.size <= targetBytes) {
      return { blob: file, original: true, width: nw, height: nh, size: file.size, padded: 0 };
    }

    var wasm = await getWasmEncoder();
    var limit = Math.min(targetBytes, kmaxB);

    if (dims) {
      var d = drawTo(dims.w, dims.h, img, nw, nh, spec && spec.kind === 'photo' ? 0.3 : 0.5);
      var enc = await encodeCanvas(d.canvas, limit, wasm);
      if (!enc) return { blob: null };
      return await finish(enc, d.w, d.h, spec, kminB);
    }

    var scale = 1;
    for (var round = 0; round < 14; round++) {
      var w = Math.max(1, Math.round(nw * scale));
      var h = Math.max(1, Math.round(nh * scale));
      var d2 = drawTo(w, h, img, nw, nh, 0.5);
      var enc2 = await encodeCanvas(d2.canvas, limit, wasm);
      if (enc2) return await finish(enc2, w, h, spec, kminB);
      scale *= 0.78;
      if (Math.min(nw, nh) * scale < 24) break;
    }
    return { blob: null };
  }

  /* ---------------- UI ---------------- */

  function addFiles(list) {
    var imgs = Array.prototype.filter.call(list, function (f) { return f.type.indexOf('image/') === 0; });
    files = files.concat(imgs);
    goBtn.disabled = files.length === 0;
    goBtn.textContent = files.length ? 'Compress ' + files.length + ' image' + (files.length > 1 ? 's' : '') : 'Compress';
    zone.querySelector('.dz-hint').textContent = files.length
      ? files.length + ' image' + (files.length > 1 ? 's' : '') + ' selected (' + fmt(files.reduce(function (a, f) { return a + f.size; }, 0)) + ') \u2014 press Compress'
      : 'Drop images here, or click to browse';
  }

  zone.addEventListener('click', function () { fileInput.click(); });
  zone.addEventListener('dragover', function (e) { e.preventDefault(); zone.classList.add('over'); });
  zone.addEventListener('dragleave', function () { zone.classList.remove('over'); });
  zone.addEventListener('drop', function (e) {
    e.preventDefault(); zone.classList.remove('over');
    addFiles(e.dataTransfer.files);
  });
  fileInput.addEventListener('change', function () { addFiles(fileInput.files); });

  if (scenarioSel) {
    scenarioSel.addEventListener('change', function () { applyScenario(scenarioSel.value, true); });
  }

  goBtn.addEventListener('click', async function () {
    var targetKB = parseInt(targetInput.value, 10);
    if (!targetKB || targetKB < 5) { alert('Enter a target size in KB (5 or more).'); return; }
    var spec = (scenarioSel && specById[scenarioSel.value]) ? specById[scenarioSel.value] : null;
    goBtn.disabled = true;
    results.innerHTML = '';
    for (var k = 0; k < files.length; k++) {
      var f = files[k];
      var li = document.createElement('li');
      li.textContent = f.name + ' (' + fmt(f.size) + ') \u2014 compressing\u2026';
      results.appendChild(li);
      try {
        var r = await compress(f, targetKB, spec);
        li.innerHTML = '';
        if (!r.blob) {
          li.textContent = f.name + ': could not fit under ' + targetKB + ' KB';
          continue;
        }
        var name = f.name.replace(/\.[^.]+$/, '') + '-compressed.jpg';
        var url = URL.createObjectURL(r.blob);
        var a = document.createElement('a');
        a.href = url; a.download = name; a.textContent = 'Download';
        a.className = 'dl';
        var info = document.createElement('span');
        info.textContent = f.name + ': ' + fmt(f.size) + ' \u2192 ' + fmt(r.size || r.blob.size) +
          (r.original ? ' (already compliant)' : '') +
          (r.engine === 'mozjpeg' ? ' \u00b7 MozJPEG' : '') +
          (r.padded ? ' \u00b7 padded to reach ' + spec.kb_min + ' KB minimum' : '') + ' ';
        li.appendChild(info);
        if (spec) {
          var problems = [];
          if (spec.kb_min && r.size < spec.kb_min * 1024) problems.push('below ' + spec.kb_min + ' KB minimum');
          if (spec.kb_max && r.size > spec.kb_max * 1024) problems.push('above ' + spec.kb_max + ' KB maximum');
          if (typeof spec.width_px === 'number' && typeof spec.height_px === 'number' &&
              (r.width !== spec.width_px || r.height !== spec.height_px)) {
            problems.push('pixels ' + r.width + '\u00d7' + r.height + ' instead of ' + spec.width_px + '\u00d7' + spec.height_px);
          }
          var v = document.createElement('span');
          v.className = 'verdict ' + (problems.length ? 'warn' : 'ok');
          v.textContent = problems.length ? '\u26a0 ' + problems.join('; ') : '\u2713 meets ' + spec.title + ' (' + reqShort(spec) + ')';
          li.appendChild(v);
        }
        // auto-download
        var auto = document.createElement('a');
        auto.href = url; auto.download = name; auto.click();
        li.appendChild(a);
      } catch (err) {
        li.textContent = f.name + ': ' + err.message;
      }
    }
    goBtn.disabled = files.length === 0;
  });

  initSpecs();
})();
