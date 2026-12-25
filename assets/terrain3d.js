/* 3D 地形圖：three.js + AWS Terrain Tiles（terrarium 高程）+ OSM 貼圖。
   點開才載入。底座只有四面側牆、沒有頂面，避免海面閃爍（z-fighting）。
   鄉鎮紅色半透明範圍畫進貼圖；地名點隨旁白進度亮暗（時間為講稿位置估計）。 */
(function () {
  'use strict';
  var threePromise = null;
  function loadThree() {
    if (window.THREE) return Promise.resolve(window.THREE);
    if (threePromise) return threePromise;
    threePromise = new Promise(function (resolve, reject) {
      var js = document.createElement('script');
      js.src = 'https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js';
      js.onload = function () { resolve(window.THREE); };
      js.onerror = function () { reject(new Error('three.js 載入失敗')); };
      document.head.appendChild(js);
    });
    return threePromise;
  }
  function mercY(lat) {
    var r = lat * Math.PI / 180;
    return Math.log(Math.tan(r) + 1 / Math.cos(r));
  }
  function tileXY(lat, lng, z) {
    var n = Math.pow(2, z);
    return [(lng + 180) / 360 * n, (1 - mercY(lat) / Math.PI) / 2 * n];
  }
  function loadImg(url) {
    return new Promise(function (resolve) {
      var img = new Image();
      img.crossOrigin = 'anonymous';
      img.onload = function () { resolve(img); };
      img.onerror = function () { resolve(null); };
      img.src = url;
    });
  }
  // 把圖磚拼到 canvas，裁出 bbox（mercator 座標）
  function tileCanvas(bbox, z, urlFn) {
    var nw = tileXY(bbox.lat1, bbox.lng0, z), se = tileXY(bbox.lat0, bbox.lng1, z);
    var tx0 = Math.floor(nw[0]), ty0 = Math.floor(nw[1]);
    var tx1 = Math.floor(se[0]), ty1 = Math.floor(se[1]);
    var W = Math.round((se[0] - nw[0]) * 256), H = Math.round((se[1] - nw[1]) * 256);
    var canvas = document.createElement('canvas');
    canvas.width = Math.max(2, W); canvas.height = Math.max(2, H);
    var ctx = canvas.getContext('2d');
    ctx.fillStyle = '#aad3df'; ctx.fillRect(0, 0, W, H);
    var jobs = [];
    for (var tx = tx0; tx <= tx1; tx++) for (var ty = ty0; ty <= ty1; ty++) {
      (function (tx, ty) {
        jobs.push(loadImg(urlFn(z, tx, ty)).then(function (img) {
          if (img) ctx.drawImage(img, Math.round((tx - nw[0]) * 256), Math.round((ty - nw[1]) * 256));
          return !!img;
        }));
      })(tx, ty);
    }
    return Promise.all(jobs).then(function (oks) {
      return { canvas: canvas, any: oks.some(Boolean), z: z, nw: nw, se: se };
    });
  }
  function bboxOf(data) {
    var pts = [];
    function walk(c) {
      if (typeof c[0] === 'number') { pts.push(c); return; }
      c.forEach(walk);
    }
    if (data.boundary) walk(data.boundary.geometry.coordinates);
    data.places.forEach(function (p) { pts.push([p.lng, p.lat]); });
    var lngs = pts.map(function (p) { return p[0]; }), lats = pts.map(function (p) { return p[1]; });
    var lng0 = Math.min.apply(null, lngs), lng1 = Math.max.apply(null, lngs);
    var lat0 = Math.min.apply(null, lats), lat1 = Math.max.apply(null, lats);
    var padX = Math.max(0.02, (lng1 - lng0) * 0.3), padY = Math.max(0.015, (lat1 - lat0) * 0.3);
    return { lng0: lng0 - padX, lng1: lng1 + padX, lat0: lat0 - padY, lat1: lat1 + padY };
  }
  function pickZoom(bbox) {
    for (var z = 13; z >= 9; z--) {
      var nw = tileXY(bbox.lat1, bbox.lng0, z), se = tileXY(bbox.lat0, bbox.lng1, z);
      if (se[0] - nw[0] <= 5 && se[1] - nw[1] <= 5) return z;
    }
    return 9;
  }

  function build(details) {
    if (details.dataset.inited) return;
    details.dataset.inited = '1';
    var no = details.dataset.ep;
    var data = window.TWData(no);
    var article = details.closest('.ep');
    var audio = article.querySelector('audio');
    var view = details.querySelector('.t3dview');
    var status = details.querySelector('.t3dstatus');
    var autoBtn = details.querySelector('.t3dauto');
    var resetBtn = details.querySelector('.t3dreset');
    var slider = details.querySelector('.t3dheight');
    var showAllBox = article.querySelector('.showall');
    if (!data || !data.places.length) { status.textContent = '這一集還沒有 3D 地形資料。'; return; }
    status.textContent = '載入地形中…';
    var bbox = bboxOf(data);
    var z = pickZoom(bbox);
    Promise.all([
      loadThree(),
      tileCanvas(bbox, z, function (zz, x, y) {
        return 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/' + zz + '/' + x + '/' + y + '.png';
      }),
      tileCanvas(bbox, z, function (zz, x, y) {
        return 'https://tile.openstreetmap.org/' + zz + '/' + x + '/' + y + '.png';
      })
    ]).then(function (res) {
      var THREE = res[0], elev = res[1], osm = res[2];
      if (!elev.any) throw new Error('高程圖磚載入失敗');
      var ectx = elev.canvas.getContext('2d');
      var eimg = ectx.getImageData(0, 0, elev.canvas.width, elev.canvas.height).data;
      function elevAt(u, v) { // u,v 0..1（v 由北到南）
        var x = Math.min(elev.canvas.width - 1, Math.max(0, Math.floor(u * elev.canvas.width)));
        var y = Math.min(elev.canvas.height - 1, Math.max(0, Math.floor(v * elev.canvas.height)));
        var i = (y * elev.canvas.width + x) * 4;
        var m = eimg[i] * 256 + eimg[i + 1] + eimg[i + 2] / 256 - 32768;
        return Math.max(0, m);
      }
      // 貼圖：OSM + 紅色半透明鄉鎮範圍
      var tctx = osm.canvas.getContext('2d');
      function texXY(lng, lat) {
        var t = tileXY(lat, lng, z);
        return [(t[0] - osm.nw[0]) * 256, (t[1] - osm.nw[1]) * 256];
      }
      if (data.boundary) {
        var geom = data.boundary.geometry;
        var polys = geom.type === 'Polygon' ? [geom.coordinates] : geom.coordinates;
        polys.forEach(function (poly) {
          poly.forEach(function (ring, ri) {
            tctx.beginPath();
            ring.forEach(function (c, i) {
              var xy = texXY(c[0], c[1]);
              if (i === 0) tctx.moveTo(xy[0], xy[1]); else tctx.lineTo(xy[0], xy[1]);
            });
            tctx.closePath();
            if (ri === 0) { tctx.fillStyle = 'rgba(200,67,43,0.18)'; tctx.fill(); }
            tctx.strokeStyle = 'rgba(200,67,43,0.95)';
            tctx.lineWidth = Math.max(2, osm.canvas.width / 400);
            tctx.stroke();
          });
        });
      }
      // 村里輪廓（綠）與河流（藍）／公路（棕）線條先淡淡畫進貼圖，同步亮線另外疊
      function drawRing(ring, fill, stroke, width) {
        tctx.beginPath();
        ring.forEach(function (c, i) {
          var xy = texXY(c[0], c[1]);
          if (i === 0) tctx.moveTo(xy[0], xy[1]); else tctx.lineTo(xy[0], xy[1]);
        });
        if (fill) { tctx.fillStyle = fill; tctx.fill(); }
        tctx.strokeStyle = stroke; tctx.lineWidth = width; tctx.stroke();
      }
      function eachRing(geom, fn) {
        var polys = geom.type === 'Polygon' ? [geom.coordinates] : geom.coordinates;
        polys.forEach(function (poly) { poly.forEach(fn); });
      }
      function eachLine(geom, fn) {
        var lines = geom.type === 'LineString' ? [geom.coordinates] : geom.coordinates;
        lines.forEach(fn);
      }
      var lineW = Math.max(2, osm.canvas.width / 500);
      if (data.villages) data.villages.features.forEach(function (f) {
        eachRing(f.geometry, function (ring) {
          drawRing(ring, 'rgba(46,125,50,0.13)', 'rgba(46,125,50,0.8)', lineW);
        });
      });
      if (data.lines) data.lines.features.forEach(function (f) {
        var col = f.properties.kind === 'river' ? 'rgba(37,99,235,0.75)' : 'rgba(180,83,9,0.75)';
        eachLine(f.geometry, function (line) { drawRing(line, null, col, lineW * 1.4); });
      });
      var latC = (bbox.lat0 + bbox.lat1) / 2;
      var widthKm = (bbox.lng1 - bbox.lng0) * 111.32 * Math.cos(latC * Math.PI / 180);
      var depthKm = (mercY(bbox.lat1) - mercY(bbox.lat0)) * 6378.137;
      var N = 128;
      var positions = [], uvs = [], indices = [], heights = [];
      for (var j = 0; j <= N; j++) {
        for (var i = 0; i <= N; i++) {
          var u = i / N, v = j / N;
          var h = elevAt(u, v) / 1000; // km
          heights.push(h);
          positions.push((u - 0.5) * widthKm, h, (v - 0.5) * depthKm);
          uvs.push(u, 1 - v);
        }
      }
      for (var jj = 0; jj < N; jj++) for (var ii = 0; ii < N; ii++) {
        var a = jj * (N + 1) + ii, b = a + 1, c = a + N + 1, d = c + 1;
        indices.push(a, c, b, b, c, d);
      }
      var geo = new THREE.BufferGeometry();
      geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
      geo.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
      geo.setIndex(indices);
      geo.computeVertexNormals();
      var tex = new THREE.CanvasTexture(osm.canvas);
      var mesh = new THREE.Mesh(geo, new THREE.MeshLambertMaterial({ map: tex }));
      var scene = new THREE.Scene();
      scene.background = new THREE.Color(0xdfe9ec);
      scene.add(new THREE.AmbientLight(0xffffff, 0.85));
      var sun = new THREE.DirectionalLight(0xffffff, 0.55);
      sun.position.set(-widthKm, widthKm, -depthKm);
      scene.add(sun);
      var group = new THREE.Group();
      group.add(mesh);
      scene.add(group);
      // 側牆（沒有頂面，避免海面閃爍）
      var baseY = -Math.max(0.25, widthKm * 0.02);
      function wall(edgeIdx) {
        var pos = [], idx = [];
        edgeIdx.forEach(function (vi, k) {
          pos.push(positions[vi * 3], heights[vi], positions[vi * 3 + 2]);
          pos.push(positions[vi * 3], baseY, positions[vi * 3 + 2]);
          if (k > 0) { var a = (k - 1) * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
        });
        var g = new THREE.BufferGeometry();
        g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
        g.setIndex(idx); g.computeVertexNormals();
        return new THREE.Mesh(g, new THREE.MeshLambertMaterial({ color: 0x8a7a68, side: THREE.DoubleSide }));
      }
      var north = [], south = [], west = [], east = [];
      for (var k2 = 0; k2 <= N; k2++) {
        north.push(k2); south.push(N * (N + 1) + k2);
        west.push(k2 * (N + 1)); east.push(k2 * (N + 1) + N);
      }
      [north, south, west, east].forEach(function (e) { group.add(wall(e)); });
      // 地名點 + 名牌
      function uvOf(lng, lat) {
        var t = tileXY(lat, lng, z);
        return [(t[0] - elev.nw[0]) / (elev.se[0] - elev.nw[0]),
                (t[1] - elev.nw[1]) / (elev.se[1] - elev.nw[1])];
      }
      var dots = data.places.map(function (p, i) {
        var uv = uvOf(p.lng, p.lat);
        var h = elevAt(uv[0], uv[1]) / 1000;
        var r = Math.max(0.12, widthKm * 0.007);
        var dot = new THREE.Mesh(
          new THREE.SphereGeometry(r, 12, 10),
          new THREE.MeshBasicMaterial({ color: 0xc8432b, transparent: true, opacity: 0 })
        );
        dot.position.set((uv[0] - 0.5) * widthKm, h, (uv[1] - 0.5) * depthKm);
        dot.userData = { h: h, r: r };
        group.add(dot);
        var c = document.createElement('canvas'); c.width = 256; c.height = 56;
        var cx = c.getContext('2d');
        cx.font = 'bold 30px "Noto Sans TC",sans-serif';
        cx.textAlign = 'center';
        cx.fillStyle = 'rgba(255,255,255,0.85)';
        var tw = Math.min(250, cx.measureText(p.name).width + 16);
        cx.fillRect(128 - tw / 2, 6, tw, 42);
        cx.fillStyle = '#7a2415';
        cx.fillText(p.name, 128, 38, 244);
        var sp = new THREE.Sprite(new THREE.SpriteMaterial({
          map: new THREE.CanvasTexture(c), transparent: true, opacity: 0, depthTest: false
        }));
        var sw = Math.max(2.2, widthKm * 0.16);
        sp.scale.set(sw, sw * 56 / 256, 1);
        sp.position.copy(dot.position);
        sp.userData = { h: h, sw: sw };
        group.add(sp);
        return { dot: dot, label: sp, place: p };
      });
      // 同步亮線：村里輪廓／河流／公路貼著地形，隨旁白亮暗
      var overlayLines = [];
      function addOverlay(coords, color, feat, closed) {
        var pos = [], hs = [];
        coords.forEach(function (c) {
          var uv = uvOf(c[0], c[1]);
          var h = elevAt(uv[0], uv[1]) / 1000;
          hs.push(h);
          pos.push((uv[0] - 0.5) * widthKm, h, (uv[1] - 0.5) * depthKm);
        });
        if (pos.length < 6) return;
        var g = new THREE.BufferGeometry();
        g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
        var mat = new THREE.LineBasicMaterial({ color: color, transparent: true, opacity: 0, depthTest: false });
        var line = closed ? new THREE.LineLoop(g, mat) : new THREE.Line(g, mat);
        line.renderOrder = 5;
        line.userData = { heights: hs, feat: feat };
        group.add(line);
        overlayLines.push(line);
      }
      if (data.villages) data.villages.features.forEach(function (f) {
        eachRing(f.geometry, function (ring) { addOverlay(ring, 0x2e7d32, f.properties, true); });
      });
      if (data.lines) data.lines.features.forEach(function (f) {
        var col = f.properties.kind === 'river' ? 0x2563eb : 0xb45309;
        eachLine(f.geometry, function (line) { addOverlay(line, col, f.properties, false); });
      });
      var renderer = new THREE.WebGLRenderer({ antialias: true });
      renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
      view.appendChild(renderer.domElement);
      var camera = new THREE.PerspectiveCamera(45, 1.6, 0.1, widthKm * 20);
      var theta = 0.6, phi = 0.95, dist = Math.max(widthKm, depthKm) * 1.35;
      var auto = false;
      function resize() {
        var w = view.clientWidth || 600, h = Math.round(w * 0.62);
        renderer.setSize(w, h);
        camera.aspect = w / h; camera.updateProjectionMatrix();
      }
      function applyHeight() {
        var ex = parseFloat(slider.value);
        mesh.scale.y = ex;
        group.children.forEach(function (ch) { if (ch !== mesh && ch.geometry && ch.geometry.attributes.position && ch.material && ch.material.color && ch.material.color.getHex() === 0x8a7a68) ch.scale.y = ex; });
        overlayLines.forEach(function (ln) {
          var arr = ln.geometry.attributes.position.array;
          ln.userData.heights.forEach(function (h, i) { arr[i * 3 + 1] = h * ex + 0.03; });
          ln.geometry.attributes.position.needsUpdate = true;
        });
        dots.forEach(function (d) {
          d.dot.position.y = d.dot.userData.h * ex + d.dot.userData.r * 1.4;
          d.label.position.y = d.label.userData.h * ex + Math.max(0.5, widthKm * 0.03);
        });
      }
      function dur() { return (audio.duration && isFinite(audio.duration)) ? audio.duration : data.durationSec; }
      function updateDots() {
        var t = audio.currentTime || 0, showAll = showAllBox && showAllBox.checked;
        dots.forEach(function (d) {
          var st = window.TWPlaceState(d.place, t, dur(), showAll);
          var op = st === 'hidden' ? 0 : st === 'preview' ? 0.45 : st === 'active' ? 1 : 0.55;
          d.dot.material.opacity = op;
          d.label.material.opacity = st === 'active' ? 1 : st === 'preview' ? 0.6 : 0;
          var s = st === 'active' ? 1.7 : 1;
          d.dot.scale.set(s, s, s);
        });
        overlayLines.forEach(function (ln) {
          var st = window.TWPlaceState(ln.userData.feat, t, dur(), showAll);
          ln.material.opacity = st === 'hidden' ? 0 : st === 'preview' ? 0.5 : st === 'active' ? 1 : 0.55;
        });
      }
      slider.addEventListener('input', applyHeight);
      autoBtn.addEventListener('click', function () {
        auto = !auto;
        autoBtn.textContent = auto ? '停止自動旋轉' : '自動旋轉';
      });
      resetBtn.addEventListener('click', function () {
        theta = 0.6; phi = 0.95; dist = Math.max(widthKm, depthKm) * 1.35;
      });
      var pointers = {}, lastPinch = 0;
      var el = renderer.domElement;
      el.style.touchAction = 'none';
      el.addEventListener('pointerdown', function (e) { pointers[e.pointerId] = [e.clientX, e.clientY]; el.setPointerCapture(e.pointerId); });
      el.addEventListener('pointermove', function (e) {
        if (!pointers[e.pointerId]) return;
        var prev = pointers[e.pointerId];
        pointers[e.pointerId] = [e.clientX, e.clientY];
        var ids = Object.keys(pointers);
        if (ids.length === 2) {
          var a = pointers[ids[0]], b = pointers[ids[1]];
          var dNow = Math.hypot(a[0] - b[0], a[1] - b[1]);
          if (lastPinch) dist = Math.min(widthKm * 4, Math.max(widthKm * 0.35, dist * lastPinch / dNow));
          lastPinch = dNow;
        } else {
          theta -= (e.clientX - prev[0]) * 0.008;
          phi = Math.min(1.45, Math.max(0.25, phi - (e.clientY - prev[1]) * 0.008));
        }
      });
      function endPointer(e) { delete pointers[e.pointerId]; lastPinch = 0; }
      el.addEventListener('pointerup', endPointer);
      el.addEventListener('pointercancel', endPointer);
      el.addEventListener('wheel', function (e) {
        e.preventDefault();
        dist = Math.min(widthKm * 4, Math.max(widthKm * 0.35, dist * (e.deltaY > 0 ? 1.1 : 0.9)));
      }, { passive: false });
      resize(); applyHeight(); updateDots();
      status.textContent = '拖曳旋轉、滾輪或雙指縮放。地名、綠色村里輪廓、藍色河流和棕色公路線跟著旁白出現，紅色範圍是' + data.township + '。底圖 © OpenStreetMap contributors，高程 AWS Terrain Tiles。';
      var running = true;
      details.addEventListener('toggle', function () { running = details.open; if (running) { resize(); loop(); } });
      function loop() {
        if (!running) return;
        requestAnimationFrame(loop);
        if (auto) theta += 0.004;
        camera.position.set(
          dist * Math.sin(phi) * Math.sin(theta),
          dist * Math.cos(phi),
          dist * Math.sin(phi) * Math.cos(theta)
        );
        camera.lookAt(0, 0, 0);
        updateDots();
        renderer.render(scene, camera);
      }
      loop();
    }).catch(function (err) {
      status.textContent = '3D 地形載入失敗（' + err.message + '），請看上面的動態地圖和地理位置圖。';
    });
  }

  document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('details.terrain').forEach(function (d) {
      d.addEventListener('toggle', function () { if (d.open) build(d); });
    });
  });
})();
