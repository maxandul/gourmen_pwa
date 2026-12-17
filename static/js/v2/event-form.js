/* Event-Formular (UX-2): Restaurant-Vorschlaege (Google Places ueber die eigenen
   Routen /events/places/*), sichtbare Adresse, «Restaurantangaben entfernen»
   (A-027), Sichtbarkeit bei Vorstandssitzung und Warnung bei ungespeicherten
   Aenderungen. Ohne JavaScript bleibt das Formular voll nutzbar. */
(function () {
    'use strict';

    var form = document.querySelector('[data-event-form]');
    if (!form) { return; }

    function placeField(name) { return form.querySelector('[data-place-field="' + name + '"]'); }

    var input = form.querySelector('[data-places] input[name="restaurant"]');
    var results = form.querySelector('[data-places-results]');
    var loading = form.querySelector('[data-places-loading]');
    var summary = form.querySelector('[data-place-summary]');
    var addressOut = form.querySelector('[data-place-address]');
    var website = form.querySelector('input[name="website"]');
    var kueche = form.querySelector('input[name="kueche"]');
    var sessionToken = 'session_' + Date.now() + '_' + Math.random().toString(36).slice(2, 11);
    var timer = null;

    function setAddress(text) {
        if (addressOut) { addressOut.textContent = text || ''; }
        if (summary) { summary.hidden = !text; }
    }

    function clearPlace() {
        form.querySelectorAll('[data-place-field]').forEach(function (field) { field.value = ''; });
        setAddress('');
    }

    function hideResults() {
        if (results) { results.hidden = true; results.textContent = ''; }
    }

    function showMessage(text) {
        if (!results) { return; }
        results.textContent = '';
        var p = document.createElement('p');
        p.className = 'places-no-results';
        p.textContent = text;
        results.appendChild(p);
        results.hidden = false;
    }

    function fill(details) {
        var comp = details.address_components || [];
        function part(type) {
            var found = comp.find(function (c) { return (c.types || []).indexOf(type) !== -1; });
            return found ? found.long_name : '';
        }
        var values = {
            place_id: details.place_id,
            place_name: details.name,
            place_address: details.formatted_address,
            place_lat: details.geometry && details.geometry.location ? details.geometry.location.lat : '',
            place_lng: details.geometry && details.geometry.location ? details.geometry.location.lng : '',
            place_types: JSON.stringify(details.types || []),
            place_website: details.website,
            place_maps_url: details.url,
            place_price_level: details.price_level,
            place_street_number: part('street_number'),
            place_route: part('route'),
            place_postal_code: part('postal_code'),
            place_locality: part('locality'),
            place_country: part('country')
        };
        Object.keys(values).forEach(function (name) {
            var field = placeField(name);
            if (field) { field.value = values[name] === undefined || values[name] === null ? '' : values[name]; }
        });
        if (input && details.name) { input.value = details.name; }
        if (website && details.website && !website.value) { website.value = details.website; }
        setAddress(details.formatted_address);
    }

    function select(prediction) {
        hideResults();
        if (input) { input.value = (prediction.structured_formatting && prediction.structured_formatting.main_text) || prediction.description; }
        fetch('/events/places/details?place_id=' + encodeURIComponent(prediction.place_id) + '&session_token=' + encodeURIComponent(sessionToken),
              { credentials: 'same-origin' })
            .then(function (r) { return r.json(); })
            .then(function (details) {
                if (details && !details.error) { fill(details); }
            })
            .catch(function () { showMessage('Restaurantangaben konnten nicht geladen werden. Du kannst den Namen trotzdem speichern.'); });
    }

    function render(predictions) {
        if (!results) { return; }
        if (!predictions || !predictions.length) { showMessage('Keine Restaurants gefunden'); return; }
        results.textContent = '';
        predictions.forEach(function (prediction) {
            var button = document.createElement('button');
            button.type = 'button';
            button.className = 'places-result';
            button.setAttribute('role', 'option');
            var main = document.createElement('span');
            main.className = 'places-result-main';
            main.textContent = (prediction.structured_formatting && prediction.structured_formatting.main_text) || prediction.description;
            var secondary = document.createElement('span');
            secondary.className = 'places-result-secondary';
            secondary.textContent = (prediction.structured_formatting && prediction.structured_formatting.secondary_text) || '';
            button.appendChild(main);
            button.appendChild(secondary);
            button.addEventListener('click', function () { select(prediction); });
            results.appendChild(button);
        });
        results.hidden = false;
    }

    function search(query) {
        if (loading) { loading.hidden = false; }
        fetch('/events/places/autocomplete?query=' + encodeURIComponent(query) + '&session_token=' + encodeURIComponent(sessionToken),
              { credentials: 'same-origin' })
            .then(function (r) { return r.json(); })
            .then(function (predictions) { render(Array.isArray(predictions) ? predictions : []); })
            .catch(function () { showMessage('Vorschläge konnten nicht geladen werden.'); })
            .then(function () { if (loading) { loading.hidden = true; } });
    }

    if (input && results) {
        input.addEventListener('input', function () {
            window.clearTimeout(timer);
            var query = input.value.trim();
            // Neuer Name: alte Restaurantangaben gelten nicht mehr.
            clearPlace();
            if (query.length < 2) { hideResults(); return; }
            timer = window.setTimeout(function () { search(query); }, 300);
        });
        document.addEventListener('click', function (event) {
            if (!event.target.closest('[data-places]')) { hideResults(); }
        });
        input.addEventListener('keydown', function (event) {
            if (event.key === 'Escape') { hideResults(); }
        });
    }

    var clearButton = form.querySelector('[data-place-clear]');
    if (clearButton) {
        clearButton.addEventListener('click', function () {
            clearPlace();
            [input, website, kueche].forEach(function (field) { if (field) { field.value = ''; } });
            if (input) { input.focus(); }
            dirty = true;
        });
    }

    // Vorstandssitzung: Sichtbarkeit fest «Nur Vorstand» als Text statt Auswahl.
    var typeSelect = form.querySelector('[data-event-type]');
    var audienceSelect = form.querySelector('[data-audience-select]');
    var audienceFixed = form.querySelector('[data-audience-fixed]');
    function syncAudience() {
        if (!typeSelect || !audienceSelect || !audienceFixed) { return; }
        var board = typeSelect.value === 'VORSTANDSSITZUNG';
        audienceSelect.hidden = board;
        audienceFixed.hidden = !board;
    }
    if (typeSelect) { typeSelect.addEventListener('change', syncAudience); syncAudience(); }

    // Ungespeicherte Aenderungen nicht still verlieren.
    var dirty = false;
    form.addEventListener('input', function () { dirty = true; });
    form.addEventListener('change', function () { dirty = true; });
    form.addEventListener('submit', function () { dirty = false; });
    window.addEventListener('beforeunload', function (event) {
        if (dirty) { event.preventDefault(); event.returnValue = ''; }
    });
})();
