/* API client for My Farm (/api/farm/*). */
(function () {
  'use strict';

  function req(path, opts) {
    return fetch('/api/farm' + path, opts || {}).then(function (res) {
      return res.json().catch(function () { return {}; }).then(function (data) {
        if (!res.ok) {
          throw new Error(data.detail || data.error || ('HTTP ' + res.status));
        }
        return data;
      });
    });
  }

  function jsonOpts(method, body) {
    return {
      method: method,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body)
    };
  }

  window.RMFarmApi = {
    getCatalog: function () { return req('/catalog'); },
    listFarmers: function () { return req('/farmers'); },
    createFarmer: function (data) { return req('/farmers', jsonOpts('POST', data)); },
    ensureFarmer: function (lang) {
      var savedId = null;
      try { savedId = Number(localStorage.getItem('rm-farmer-id') || '0'); } catch (e) {}
      return req('/farmers').then(function (res) {
        var list = res.farmers || [];
        var match = savedId ? list.find(function (f) { return f.id === savedId; }) : null;
        if (!match && list.length > 0) match = list[0];
        if (match) {
          try { localStorage.setItem('rm-farmer-id', String(match.id)); } catch (e) {}
          return match;
        }
        return req('/farmers', jsonOpts('POST', {
          name: 'Farmer',
          language: lang || 'en',
          location_name: 'Kolar, Karnataka'
        })).then(function (created) {
          try { localStorage.setItem('rm-farmer-id', String(created.id)); } catch (e) {}
          return created;
        });
      });
    },
    getOverview: function (farmerId) { return req('/overview?farmer_id=' + farmerId); },
    listFarms: function (farmerId) { return req('/farms?farmer_id=' + farmerId); },
    createFarm: function (data) { return req('/farms', jsonOpts('POST', data)); },
    updateFarm: function (id, data) { return req('/farms/' + id, jsonOpts('PATCH', data)); },
    listFields: function (farmerId) { return req('/fields?farmer_id=' + farmerId); },
    createField: function (data) { return req('/fields', jsonOpts('POST', data)); },
    updateField: function (id, data) { return req('/fields/' + id, jsonOpts('PATCH', data)); },
    listCycles: function (farmerId, includeArchived) {
      return req('/cycles?farmer_id=' + farmerId + '&include_archived=' + (includeArchived ? 'true' : 'false'));
    },
    getCycle: function (cycleId, farmerId, lang) {
      return req('/cycles/' + cycleId + '?farmer_id=' + farmerId + '&lang=' + encodeURIComponent(lang || 'en'));
    },
    getAdvice: function (cycleId, farmerId, lang, refresh) {
      return req('/cycles/' + cycleId + '/advice?farmer_id=' + farmerId + '&lang=' + encodeURIComponent(lang || 'en') + '&refresh=' + (refresh ? 'true' : 'false'));
    },
    searchLocations: function (q) {
      return req('/locations/search?q=' + encodeURIComponent(q));
    },
    reverseGeocode: function (lat, lon) {
      return req('/locations/reverse?lat=' + encodeURIComponent(lat) + '&lon=' + encodeURIComponent(lon));
    },
    createCycle: function (data) { return req('/cycles', jsonOpts('POST', data)); },
    updateCycle: function (cycleId, farmerId, data) {
      return req('/cycles/' + cycleId + '?farmer_id=' + farmerId, jsonOpts('PATCH', data));
    },
    archiveCycle: function (cycleId, farmerId) {
      return req('/cycles/' + cycleId + '/archive?farmer_id=' + farmerId, { method: 'POST' });
    },
    updateStage: function (cycleId, farmerId, data) {
      return req('/cycles/' + cycleId + '/stage?farmer_id=' + farmerId, jsonOpts('POST', data));
    },
    getWeather: function (fieldId, farmerId, refresh) {
      return req('/weather?field_id=' + fieldId + '&farmer_id=' + farmerId + '&refresh=' + (refresh ? 'true' : 'false'));
    },
    listSoil: function (fieldId) { return req('/soil?field_id=' + fieldId); },
    addSoil: function (data) { return req('/soil', jsonOpts('POST', data)); },
    addObservation: function (data) { return req('/observations', jsonOpts('POST', data)); },
    addPhotoObservation: function (formData) {
      return req('/observations/photo', { method: 'POST', body: formData });
    },
    chat: function (farmerId, lang, text) {
      return req('/chat', jsonOpts('POST', { farmer_id: farmerId, lang: lang, text: text }));
    },
    voice: function (formData) {
      return req('/voice', { method: 'POST', body: formData });
    },
    listNotifications: function (farmerId) { return req('/notifications?farmer_id=' + farmerId); },
    generateNotifications: function (farmerId, lang) {
      var q = '/notifications/generate?farmer_id=' + farmerId + (lang ? '&lang=' + encodeURIComponent(lang) : '');
      return req(q, { method: 'POST' });
    },
    actNotification: function (notifId, farmerId, action, minutes) {
      return req('/notifications/' + encodeURIComponent(notifId), jsonOpts('POST', {
        farmer_id: farmerId,
        action: action,
        minutes: minutes || 60
      }));
    },
    notificationHistory: function (farmerId) {
      return req('/notifications/history?farmer_id=' + farmerId);
    },
    getPrefs: function (farmerId) { return req('/notification-prefs?farmer_id=' + farmerId); },
    savePrefs: function (data) { return req('/notification-prefs', jsonOpts('PUT', data)); }
  };
})();
