/* Main UI controller for My Farm dashboard, crop details, and notifications. */
(function () {
  'use strict';

  var Api = window.RMFarmApi;
  var I18n = window.RMFarmI18n;
  var Modals = window.RMFarmModals;

  var ctx = {
    farmer: null,
    catalog: { crops: [], default_stages: [] },
    farms: [],
    fields: [],
    crops: [],
    notifications: [],
    recommendations: [],
    selectedCycleId: null,
    showArchived: false,
    lang: 'en',
    reload: reloadAll
  };

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c];
    });
  }

  function t(key, vars) { return I18n.t(ctx.lang, key, vars); }

  function applyFarmI18n() {
    document.querySelectorAll('[data-farm-i18n]').forEach(function (el) {
      el.textContent = t(el.getAttribute('data-farm-i18n'));
    });
  }

  function renderStats(overview) {
    var area = overview.total_area || { acres: 0 };
    var fieldsCount = (overview.fields || []).length;
    var activeCount = (overview.crops || []).length;
    var farmsCount = (overview.farms || []).length;
    var alertsCount = (overview.notifications || []).filter(function (n) {
      return n.status === 'pending' || n.status === 'scheduled';
    }).length;
    document.getElementById('statTotalArea').textContent = (area.acres || 0) + ' acres';
    document.getElementById('statFieldCount').textContent = fieldsCount + ' fields';
    document.getElementById('statActiveCrops').textContent = String(activeCount);
    document.getElementById('statFarmCount').textContent = farmsCount + ' farms';
    document.getElementById('statRecsCount').textContent = String((overview.recommendations || []).length);
    document.getElementById('statAlertCount').textContent = String(alertsCount);
  }

  function stagesForCrop(cropKey) {
    var crops = (ctx.catalog && ctx.catalog.crops) || [];
    var match = crops.find(function (item) { return item.id === cropKey; });
    return (match && match.stages) || (ctx.catalog && ctx.catalog.default_stages) || [];
  }

  function renderCropCards() {
    var container = document.getElementById('farmCropCards');
    if (!ctx.crops.length) {
      container.innerHTML = '<div class="farm-empty">' + esc(t('noCrops')) + '</div>';
      return;
    }
    container.innerHTML = ctx.crops.map(function (item) {
      var c = item.crop || item;
      var stages = stagesForCrop(c.crop_key);
      var idx = stages.findIndex(function (s) { return s.key === c.stage; });
      var bars = stages.map(function (s, i) {
        var cls = i < idx ? 'is-done' : (i === idx ? 'is-current' : '');
        return '<span class="stage-bar-seg ' + cls + '" title="' + esc(s.label) + '"></span>';
      }).join('');
      var selected = c.id === ctx.selectedCycleId ? 'is-selected' : '';
      var harvest = item.harvest_window ? '<p class="crop-card-sub">' + esc(t('harvestWindow', item.harvest_window)) + '</p>' : '';
      return '<article class="crop-card ' + selected + '" data-cycle-id="' + c.id + '">' +
        '<div class="crop-card-head"><div>' +
          '<h4 class="crop-card-title">' + esc(c.crop_name) + (c.variety ? ' · ' + esc(c.variety) : '') + '</h4>' +
          '<p class="crop-card-sub">' + esc((c.farm_name || '') + ' · ' + (c.field_name || '')) + '</p>' +
        '</div><span class="stage-pill">' + esc(item.stage_label || c.stage) + '</span></div>' +
        '<div class="crop-meta-row">' +
          '<span>' + esc(t('daysAfterSowing', { days: item.days_after_sowing })) + '</span>' +
          (c.area ? '<span>' + esc(c.area + ' ' + (c.area_unit || 'acres')) + '</span>' : '') +
          (c.irrigation_method ? '<span>' + esc(c.irrigation_method) + '</span>' : '') +
        '</div>' +
        '<div class="stage-bar">' + bars + '</div>' +
        harvest +
      '</article>';
    }).join('');
  }

  function renderDetail(detail) {
    var panel = document.getElementById('farmCropDetail');
    if (!detail) { panel.hidden = true; panel.innerHTML = ''; return; }
    panel.hidden = false;
    var c = detail.crop;
    var stages = stagesForCrop(c.crop_key);
    var idx = stages.findIndex(function (s) { return s.key === c.stage; });
    var timeline = stages.map(function (s, i) {
      var cls = i < idx ? 'is-done' : (i === idx ? 'is-current' : '');
      return '<button type="button" class="timeline-step ' + cls + '" data-set-stage="' + esc(s.key) + '">' + esc(s.label) + '</button>';
    }).join('');

    var weather = detail.weather;
    var weatherHtml = (!weather || weather.error)
      ? '<p class="stat-meta">' + esc(weather && weather.error ? weather.error : 'Weather unavailable.') + '</p>'
      : '<p><b>' + esc(weather.location || '') + '</b> · ' + Math.round(weather.current.temperature_c) + '°C · ' + esc(weather.current.condition) + '</p>' +
        '<ul class="farm-list-compact">' + (weather.daily || []).slice(0, 3).map(function (d) {
          return '<li>' + esc(d.date) + ': ' + Math.round(d.temp_max_c) + '°C, Rain ' + d.precipitation_mm + ' mm (' + d.precip_prob_pct + '%)</li>';
        }).join('') + '</ul>';

    var soilRecords = (detail.soil && detail.soil.records) || [];
    var soilHtml = soilRecords.length
      ? '<ul class="farm-list-compact">' + soilRecords.slice(0, 3).map(function (r) {
          var bCls = r.verification_status === 'verified_lab' ? 'soil-verified' : (r.verification_status === 'farmer_reported' ? 'soil-reported' : 'soil-estimated');
          var label = r.verification_status.replace('_', ' ');
          return '<li><b>' + esc(r.soil_type || 'Soil record') + '</b><span class="soil-badge ' + bCls + '">' + esc(label) + '</span>' +
            '<div class="stat-meta">Source: ' + esc(r.source) + (r.ph != null ? ' · pH ' + r.ph : '') + '</div></li>';
        }).join('') + '</ul>'
      : '<p class="stat-meta">No soil records yet. Add a Soil Health Card or field observation.</p>';

    var obsHtml = (detail.observations || []).length
      ? '<ul class="farm-list-compact">' + detail.observations.slice(0, 4).map(function (o) {
          return '<li><b>' + esc(o.kind) + '</b>' + (o.note ? ': ' + esc(o.note) : '') +
            (o.limitations ? '<div class="stat-meta">' + esc(o.limitations) + '</div>' : '') + '</li>';
        }).join('') + '</ul>'
      : '<p class="stat-meta">No observations recorded.</p>';

    var recsHtml = (detail.recommendations || []).length
      ? '<ul class="farm-list-compact">' + detail.recommendations.map(function (r) {
          return '<li><b>' + esc(r.title) + '</b><div>' + esc(r.action) + '</div><div class="stat-meta">' + esc(r.reason) + ' (Confidence: ' + Math.round((r.confidence || 0.5) * 100) + '%)</div></li>';
        }).join('') + '</ul>'
      : '<p class="stat-meta">No recommendations yet.</p>';

    panel.innerHTML = '<div class="detail-header"><div>' +
      '<h3>' + esc(c.crop_name) + (c.variety ? ' · ' + esc(c.variety) : '') + '</h3>' +
      '<p class="stat-meta">' + esc(c.farm_name + ' · ' + c.field_name) + ' · ' + esc(t('daysAfterSowing', { days: detail.days_after_sowing })) + '</p>' +
    '</div><div class="detail-actions">' +
      '<button type="button" class="btn-secondary btn-sm" id="detailEditBtn">' + esc(t('editCrop')) + '</button>' +
      '<button type="button" class="btn-secondary btn-sm" id="detailArchiveBtn">' + esc(t('archiveCrop')) + '</button>' +
    '</div></div>' +
    '<div class="detail-panel" style="margin-bottom:14px"><h4>' + esc(t('stageTimeline')) + '</h4><div class="timeline">' + timeline + '</div></div>' +
    '<div class="detail-grid">' +
      '<div class="detail-panel"><h4>' + esc(t('weatherOverview')) + ' <button type="button" class="btn-secondary btn-sm" id="detailRefreshWeather">Refresh</button></h4>' + weatherHtml + '</div>' +
      '<div class="detail-panel"><h4>' + esc(t('soilOverview')) + ' <button type="button" class="btn-secondary btn-sm" id="detailAddSoil">' + esc(t('addSoil')) + '</button></h4>' + soilHtml + '</div>' +
      '<div class="detail-panel"><h4>' + esc(t('recommendationsTitle')) + '</h4>' + recsHtml + '</div>' +
      '<div class="detail-panel"><h4>' + esc(t('observationsTitle')) + ' <button type="button" class="btn-secondary btn-sm" id="detailAddObs">' + esc(t('addObservation')) + '</button></h4>' + obsHtml + '</div>' +
    '</div>';

    panel.querySelectorAll('[data-set-stage]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        Api.updateStage(c.id, ctx.farmer.id, { stage: btn.getAttribute('data-set-stage') })
          .then(function () { return reloadAll(c.id); });
      });
    });
    document.getElementById('detailEditBtn').addEventListener('click', function () { Modals.openCrop(ctx, c, 'manual'); });
    document.getElementById('detailArchiveBtn').addEventListener('click', function () {
      Api.archiveCycle(c.id, ctx.farmer.id).then(function () { ctx.selectedCycleId = null; reloadAll(); });
    });
    document.getElementById('detailRefreshWeather').addEventListener('click', function () {
      Api.getWeather(c.field_id, ctx.farmer.id, true).then(function () { loadDetail(c.id); });
    });
    document.getElementById('detailAddSoil').addEventListener('click', function () { Modals.openSoil(ctx, c); });
    document.getElementById('detailAddObs').addEventListener('click', function () { Modals.openObs(ctx, c); });
  }

  function renderNotifications() {
    var list = document.getElementById('farmNotifList');
    if (!ctx.notifications.length) {
      list.innerHTML = '<div class="farm-empty">' + esc(t('noNotifs')) + '</div>';
      return;
    }
    list.innerHTML = ctx.notifications.map(function (n) {
      var cls = (n.priority === 'high' ? 'is-high ' : '') + (n.status === 'read' ? 'is-read' : '');
      return '<div class="notif-item ' + cls + '" data-nid="' + esc(n.notification_id) + '">' +
        '<div class="notif-item-top"><strong>' + esc(n.title) + '</strong><span class="badge">' + esc(n.status) + '</span></div>' +
        '<p>' + esc(n.message) + '</p>' +
        '<div class="notif-actions">' +
          '<button type="button" data-nact="play">' + esc(t('playAlert')) + '</button>' +
          '<button type="button" data-nact="read">' + esc(t('markRead')) + '</button>' +
          '<button type="button" data-nact="complete">' + esc(t('markDone')) + '</button>' +
          '<button type="button" data-nact="snooze">' + esc(t('snooze')) + '</button>' +
          '<button type="button" data-nact="dismiss">' + esc(t('dismiss')) + '</button>' +
        '</div></div>';
    }).join('');
  }

  function renderActivities() {
    var list = document.getElementById('farmActivityList');
    if (!ctx.recommendations.length) {
      list.innerHTML = '<div class="farm-empty">' + esc(t('noActivities')) + '</div>';
      return;
    }
    list.innerHTML = ctx.recommendations.slice(0, 6).map(function (r) {
      return '<div class="notif-item"><strong>' + esc(r.title) + '</strong><p>' + esc(r.action) + '</p></div>';
    }).join('');
  }

  function loadDetail(cycleId) {
    if (!cycleId) { renderDetail(null); return Promise.resolve(); }
    return Api.getCycle(cycleId, ctx.farmer.id, ctx.lang).then(renderDetail).catch(function () { renderDetail(null); });
  }

  function reloadAll(selectId) {
    if (!ctx.farmer) return Promise.resolve();
    if (selectId !== undefined) ctx.selectedCycleId = selectId;
    return Promise.all([
      Api.getOverview(ctx.farmer.id),
      Api.listFarms(ctx.farmer.id),
      Api.listFields(ctx.farmer.id),
      Api.listCycles(ctx.farmer.id, ctx.showArchived),
      Api.listNotifications(ctx.farmer.id),
      Api.notificationHistory(ctx.farmer.id)
    ]).then(function (res) {
      var overview = res[0];
      ctx.farms = res[1].farms || [];
      ctx.fields = res[2].fields || [];
      ctx.crops = res[3].crops || [];
      ctx.notifications = res[4].notifications || [];
      var history = res[5].history || [];
      ctx.recommendations = overview.recommendations || [];
      renderStats(overview);
      renderCropCards();
      renderNotifications();
      renderActivities();
      document.getElementById('farmNotifHistory').innerHTML = history.slice(0, 8).map(function (h) {
        return '<div>' + esc(h.notification_id + ' · ' + h.action + ' · ' + h.at) + '</div>';
      }).join('') || '<div>No history yet.</div>';
      if (!ctx.selectedCycleId && ctx.crops.length) {
        ctx.selectedCycleId = (ctx.crops[0].crop || ctx.crops[0]).id;
      }
      return loadDetail(ctx.selectedCycleId);
    });
  }

  function init() {
    if (window.RMApp && window.RMApp.getLang) ctx.lang = window.RMApp.getLang();
    applyFarmI18n();

    Promise.all([Api.getCatalog(), Api.ensureFarmer(ctx.lang)]).then(function (res) {
      ctx.catalog = res[0];
      ctx.farmer = res[1];
      return reloadAll();
    }).catch(function () {});

    document.getElementById('farmAddCropBtn').addEventListener('click', function () { Modals.openCrop(ctx, null, 'manual'); });
    document.getElementById('farmVoiceAddBtn').addEventListener('click', function () { Modals.openCrop(ctx, null, 'voice'); });
    document.getElementById('farmManageFieldsBtn').addEventListener('click', function () { Modals.openFields(ctx); });
    document.getElementById('farmNotifPrefsBtn').addEventListener('click', function () { Modals.openPrefs(ctx); });
    document.getElementById('farmRefreshAlertsBtn').addEventListener('click', function () {
      Api.generateNotifications(ctx.farmer.id).then(function () { return reloadAll(); });
    });
    document.getElementById('farmShowArchived').addEventListener('change', function (e) {
      ctx.showArchived = e.target.checked;
      ctx.selectedCycleId = null;
      reloadAll();
    });
    document.getElementById('farmModalClose').addEventListener('click', Modals.close);
    document.getElementById('farmModalBackdrop').addEventListener('click', function (e) {
      if (e.target.id === 'farmModalBackdrop') Modals.close();
    });

    document.getElementById('farmCropCards').addEventListener('click', function (e) {
      var card = e.target.closest('.crop-card');
      if (!card) return;
      ctx.selectedCycleId = Number(card.getAttribute('data-cycle-id'));
      renderCropCards();
      loadDetail(ctx.selectedCycleId);
    });

    document.getElementById('farmNotifList').addEventListener('click', function (e) {
      var btn = e.target.closest('[data-nact]');
      if (!btn) return;
      var item = btn.closest('.notif-item');
      var nid = item.getAttribute('data-nid');
      var act = btn.getAttribute('data-nact');
      if (act === 'play') {
        var notif = ctx.notifications.find(function (n) { return n.notification_id === nid; });
        if (notif && window.RMApp && window.RMApp.speak) {
          window.RMApp.speak(notif.title + '. ' + notif.message, notif.language || ctx.lang, btn);
        }
        return;
      }
      Api.actNotification(nid, ctx.farmer.id, act, 60).then(function () { return reloadAll(); });
    });

    document.addEventListener('rm:langchange', function (e) {
      ctx.lang = (e.detail && e.detail.lang) || 'en';
      applyFarmI18n();
      reloadAll();
    });
    document.addEventListener('rm:chatfarmupdate', function () { reloadAll(); });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
