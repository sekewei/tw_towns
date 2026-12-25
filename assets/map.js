/* 動態地圖：Leaflet + OSM，圖徵隨旁白進度預告／亮起／變暗。
   出現時間用講稿位置估計（frac × 音檔秒數），不是逐字對時。 */
(function () {
  'use strict';
  var leafletPromise = null;
  function loadLeaflet() {
    if (window.L) return Promise.resolve(window.L);
    if (leafletPromise) return leafletPromise;
    leafletPromise = new Promise(function (resolve, reject) {
      var css = document.createElement('link');
      css.rel = 'stylesheet';
      css.href = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.css';
      document.head.appendChild(css);
      var js = document.createElement('script');
      js.src = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.js';
      js.onload = function () { resolve(window.L); };
      js.onerror = function () { reject(new Error('Leaflet 載入失敗')); };
      document.head.appendChild(js);
    });
    return leafletPromise;
  }

  // 狀態：hidden 未提到 / preview 快提到（25 秒內）/ active 正在提 / past 提過變暗
  window.TWPlaceState = function (place, t, dur, showAll) {
    if (showAll) return 'past';
    if (place.frac == null || !dur) return 'hidden';
    var mt = place.frac * dur;
    if (t < mt - 25) return 'hidden';
    if (t < mt) return 'preview';
    if (t < mt + 30) return 'active';
    return 'past';
  };
  window.TWData = function (no) {
    var el = document.getElementById('data-' + no);
    return el ? JSON.parse(el.textContent) : null;
  };

  function initSection(sec) {
    if (sec.dataset.inited) return;
    sec.dataset.inited = '1';
    var no = sec.dataset.ep;
    var data = window.TWData(no);
    var article = sec.closest('.ep');
    var audio = article.querySelector('audio');
    var box = sec.querySelector('.mapbox');
    var listEl = sec.querySelector('.placelist');
    var statusEl = sec.querySelector('.nowplace');
    var toggle = sec.querySelector('.showall');
    if (!data || !data.places || !data.places.length) {
      box.innerHTML = '<p class="mapmsg">這一集還沒有動態地圖資料，請看下面的地理位置圖。</p>';
      return;
    }
    var places = data.places;
    // 河流／公路線條 + 村里輪廓（講稿順序）
    var lineFeats = (data.lines && data.lines.features) || [];
    var villageFeats = (data.villages && data.villages.features) || [];
    var featureListEl = sec.querySelector('.featurelist');
    var featureItems = [];
    if (featureListEl) {
      var all = lineFeats.map(function (f) {
        return { name: f.properties.name, frac: f.properties.frac,
                 tag: f.properties.kind === 'river' ? '河' : (f.properties.name.indexOf('鐵路') >= 0 ? '鐵路' : '路') };
      }).concat(villageFeats.map(function (f) {
        return { name: f.properties.name, frac: f.properties.frac, tag: '村' };
      })).sort(function (a, b) { return (a.frac || 9) - (b.frac || 9); });
      featureItems = all.map(function (p) {
        var li = document.createElement('li');
        var btn = document.createElement('button');
        btn.type = 'button';
        btn.textContent = p.tag + ' ' + p.name;
        btn.title = '跳到提到這裡的地方';
        btn.addEventListener('click', function () { seek(p); });
        li.appendChild(btn);
        featureListEl.appendChild(li);
        li._feat = p;
        return li;
      });
    }
    // 地名清單（講稿順序）
    var items = places.map(function (p, i) {
      var li = document.createElement('li');
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.textContent = (i + 1) + '. ' + p.name;
      btn.title = '跳到提到這裡的地方';
      btn.addEventListener('click', function () { seek(p); });
      li.appendChild(btn);
      listEl.appendChild(li);
      return li;
    });
    function dur() { return (audio.duration && isFinite(audio.duration)) ? audio.duration : data.durationSec; }
    function seek(p) {
      if (p.frac == null) return;
      audio.currentTime = Math.max(0, p.frac * dur());
      audio.play();
    }
    loadLeaflet().then(function (L) {
      var map = L.map(box, { scrollWheelZoom: false });
      L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 18,
        attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
      }).addTo(map);
      var bounds = null;
      if (data.boundary) {
        var layer = L.geoJSON(data.boundary, {
          style: { color: '#c8432b', weight: 3, fillColor: '#c8432b', fillOpacity: 0.15 }
        }).addTo(map);
        bounds = layer.getBounds();
      }
      // 村里透明輪廓（綠）與河流（藍）／公路（棕）線條，隨旁白亮暗
      function featStyle(f, st) {
        var p = f.properties;
        if (st === 'hidden') return { opacity: 0, fillOpacity: 0, weight: 1 };
        if (p.kind === 'river') return { color: '#2563eb', weight: st === 'active' ? 6 : 3.5,
          opacity: st === 'preview' ? 0.45 : st === 'active' ? 1 : 0.5, fillOpacity: 0 };
        if (p.kind === 'road') return { color: p.name.indexOf('鐵路') >= 0 ? '#555555' : '#b45309',
          weight: st === 'active' ? 6 : 3.5, dashArray: p.name.indexOf('鐵路') >= 0 ? '6 5' : null,
          opacity: st === 'preview' ? 0.45 : st === 'active' ? 1 : 0.5, fillOpacity: 0 };
        return { color: '#2e7d32', weight: st === 'active' ? 3.5 : 1.8,
          opacity: st === 'preview' ? 0.5 : st === 'active' ? 1 : 0.55,
          fillColor: '#2e7d32', fillOpacity: st === 'preview' ? 0.07 : st === 'active' ? 0.24 : 0.11 };
      }
      var featLayers = [];
      function addFeats(feats) {
        feats.forEach(function (f) {
          var layer = L.geoJSON(f, { style: featStyle(f, 'hidden') });
          layer.bindTooltip(f.properties.name, { sticky: true });
          layer.on('click', function () { seek(f.properties); });
          layer.addTo(map);
          featLayers.push({ f: f, layer: layer });
        });
      }
      addFeats(villageFeats);
      addFeats(lineFeats);
      var markers = places.map(function (p, i) {
        var icon = L.divIcon({
          className: 'pinwrap',
          html: '<span class="pin">' + (i + 1) + '</span>',
          iconSize: [24, 24], iconAnchor: [12, 12]
        });
        var m = L.marker([p.lat, p.lng], { icon: icon, opacity: 0 });
        m.bindTooltip(p.name, { direction: 'top', offset: [0, -12] });
        m.on('click', function () { seek(p); });
        m.addTo(map);
        return m;
      });
      if (bounds && bounds.isValid()) {
        map.fitBounds(bounds.pad(0.25));
      } else {
        map.fitBounds(L.latLngBounds(places.map(function (p) { return [p.lat, p.lng]; })).pad(0.15));
      }
      function update() {
        var t = audio.currentTime || 0;
        var d = dur();
        var showAll = toggle.checked;
        var nowName = '';
        places.forEach(function (p, i) {
          var st = window.TWPlaceState(p, t, d, showAll);
          var el = markers[i].getElement();
          markers[i].setOpacity(st === 'hidden' ? 0 : 1);
          if (el) {
            el.style.pointerEvents = st === 'hidden' ? 'none' : '';
            var pin = el.querySelector('.pin');
            if (pin) pin.className = 'pin pin-' + st;
          }
          items[i].className = 'pl-' + st;
          if (st === 'active') nowName = p.name;
          else if (st === 'preview' && !nowName) nowName = '快提到：' + p.name;
        });
        featLayers.forEach(function (fl) {
          var st = window.TWPlaceState(fl.f.properties, t, d, showAll);
          fl.layer.setStyle(featStyle(fl.f, st));
          if (st === 'active') nowName = fl.f.properties.name;
        });
        featureItems.forEach(function (li) {
          li.className = 'pl-' + window.TWPlaceState(li._feat, t, d, showAll);
        });
        statusEl.textContent = showAll ? '全部顯示中' : (nowName ? '現在提到：' + nowName : '按播放，地名會跟著旁白出現');
      }
      toggle.addEventListener('change', update);
      audio.addEventListener('timeupdate', update);
      audio.addEventListener('seeked', update);
      audio.addEventListener('loadedmetadata', update);
      setInterval(function () { if (!audio.paused) update(); }, 500);
      update();
      setTimeout(function () { map.invalidateSize(); }, 200);
    }).catch(function () {
      box.innerHTML = '<p class="mapmsg">動態地圖載入失敗（可能是網路擋住地圖程式），請看下面的地理位置圖。</p>';
    });
  }

  document.addEventListener('DOMContentLoaded', function () {
    var secs = document.querySelectorAll('.dynmap');
    if ('IntersectionObserver' in window) {
      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (en) {
          if (en.isIntersecting) { initSection(en.target); io.unobserve(en.target); }
        });
      }, { rootMargin: '300px' });
      secs.forEach(function (s) { io.observe(s); });
    } else {
      secs.forEach(initSection);
    }
  });
})();
