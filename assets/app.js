/* SizeCraft — client-side image compressor (no upload) */
(function () {
  var zone = document.getElementById('drop');
  var fileInput = document.getElementById('file');
  var targetInput = document.getElementById('target');
  var goBtn = document.getElementById('go');
  var results = document.getElementById('results');
  var files = [];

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

  async function compress(file, targetKB) {
    var targetBytes = targetKB * 1024;
    if (file.size <= targetBytes) return { blob: file, original: true };
    var img = await loadImage(file);
    var scale = 1;
    for (var round = 0; round < 14; round++) {
      var w = Math.max(1, Math.round(img.naturalWidth * scale));
      var h = Math.max(1, Math.round(img.naturalHeight * scale));
      var c = document.createElement('canvas');
      c.width = w; c.height = h;
      var ctx = c.getContext('2d');
      ctx.fillStyle = '#ffffff';
      ctx.fillRect(0, 0, w, h);
      ctx.drawImage(img, 0, 0, w, h);
      var lo = 0.02, hi = 0.92, best = null;
      for (var i = 0; i < 9; i++) {
        var q = (lo + hi) / 2;
        var b = await toBlob(c, q);
        if (!b) break;
        if (b.size <= targetBytes) { best = b; lo = q; } else { hi = q; }
      }
      if (best) return { blob: best, original: false };
      scale *= 0.78;
      if (Math.min(img.naturalWidth, img.naturalHeight) * scale < 24) break;
    }
    return { blob: null, original: false };
  }

  function addFiles(list) {
    var imgs = Array.prototype.filter.call(list, function (f) { return f.type.indexOf('image/') === 0; });
    files = files.concat(imgs);
    goBtn.disabled = files.length === 0;
    goBtn.textContent = files.length ? 'Compress ' + files.length + ' image' + (files.length > 1 ? 's' : '') : 'Compress';
    zone.querySelector('.dz-hint').textContent = files.length
      ? files.length + ' image' + (files.length > 1 ? 's' : '') + ' selected (' + fmt(files.reduce(function (a, f) { return a + f.size; }, 0)) + ') — press Compress'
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

  goBtn.addEventListener('click', async function () {
    var targetKB = parseInt(targetInput.value, 10);
    if (!targetKB || targetKB < 5) { alert('Enter a target size in KB (5 or more).'); return; }
    goBtn.disabled = true;
    results.innerHTML = '';
    for (var k = 0; k < files.length; k++) {
      var f = files[k];
      var li = document.createElement('li');
      li.textContent = f.name + ' (' + fmt(f.size) + ') — compressing…';
      results.appendChild(li);
      try {
        var r = await compress(f, targetKB);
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
        info.textContent = f.name + ': ' + fmt(f.size) + ' → ' + fmt(r.blob.size) +
          (r.original ? ' (already under ' + targetKB + ' KB)' : '') + ' ';
        // auto-download
        var auto = document.createElement('a');
        auto.href = url; auto.download = name; auto.click();
        li.appendChild(info); li.appendChild(a);
      } catch (err) {
        li.textContent = f.name + ': ' + err.message;
      }
    }
    goBtn.disabled = files.length === 0;
  });
})();
