const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

for (const template of ['templates/events/edit.html', 'templates/admin/create_event.html']) {
  function harness() {
    const html = fs.readFileSync(template, 'utf8');
    const source = html.slice(html.indexOf('class PlacesAutocomplete'), html.indexOf('// Initialize when DOM is loaded'));
    const fields = {};
    function field(name) {
      if (!fields[name]) {
        let value = 'old synthetic value';
        fields[name] = { get value() { return value; }, set value(v) { value = String(v); } };
      }
      return fields[name];
    }
    const context = { document: {
      getElementById: field,
      querySelector: selector => field(selector.match(/name="([^"]+)"/)[1]),
    } };
    vm.runInNewContext(source + '\nglobalThis.Controller = PlacesAutocomplete;', context);
    const controller = Object.create(context.Controller.prototype);
    controller.showSuccessMessage = () => {};
    return { controller, field };
  }

  test(`${template}: choosing another place clears absent old details and website`, () => {
    const { controller, field } = harness();
    controller.fillFormFields({ place_id: 'new', name: 'New place', formatted_address: 'New address' });
    for (const name of ['place_lat', 'place_lng', 'place_price_level', 'place_website',
      'place_maps_url', 'place_street_number', 'place_route', 'place_postal_code',
      'place_locality', 'place_country', 'website']) {
      assert.equal(field(name).value, '', name);
    }
    assert.equal(field('restaurant').value, 'New place');
    assert.equal(field('place_id').value, 'new');
    assert.equal(field('place_types').value, '[]');
  });

  test(`${template}: zero coordinates and zero price survive selection`, () => {
    const { controller, field } = harness();
    controller.fillFormFields({ place_id: 'zero', name: 'Zero place', price_level: 0,
      geometry: { location: { lat: 0, lng: 0 } }, types: ['restaurant'] });
    for (const name of ['place_lat', 'place_lng', 'place_price_level']) assert.equal(field(name).value, '0');
    assert.equal(field('place_types').value, '["restaurant"]');
  });

  test(`${template}: street number and route populate separate fields`, () => {
    const { controller, field } = harness();
    controller.fillFormFields({ place_id: 'street', name: 'Street place', address_components: [
      { types: ['route'], long_name: 'Example Street' },
      { types: ['street_number'], long_name: '42' },
    ] });
    assert.equal(field('place_street_number').value, '42');
    assert.equal(field('place_route').value, 'Example Street');
  });
}
