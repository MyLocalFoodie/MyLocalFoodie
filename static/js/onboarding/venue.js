/* Add one or more venues to the signed-in manager's company. */
(async function () {
  'use strict';

  const ob = window.Onboarding;
  const venues = [ob.newVenue()];
  const saved = [];

  let company;
  let managers;
  try {
    const [companies, people] = await Promise.all([ob.api('companies'), ob.api('managers')]);
    [company] = companies;
    if (!company) throw new Error("Your account isn't linked to a registered company.");
    managers = people.map((p) => ({ value: p.linking_id, label: `${p.name} (${p.role_name})` }));
    if (!managers.length) throw new Error('A venue needs a front of house or administration manager. Add one as staff first.');
  } catch (error) {
    ob.showError(error);
    return;
  }

  async function submit() {
    try {
      saved.push(...await ob.saveVenues(venues, { company_id: company.company_id }));
    } catch (error) {
      saved.push(...error.saved);
      if (error.saved.length) error.message += ` Already saved: ${error.saved.map((v) => v.venue_name).join(', ')}.`;
      throw error;
    }
    ob.page({ title: saved.length === 1 ? 'Venue added' : 'Venues added' }, [
      ...saved.map((v) => ob.summary(v.venue_name, [['Venue ID', v.venue_id], ['Work areas', v.work_areas.join(', ')]])),
      ob.el('div', { className: 'ob-actions' }, ob.el('a', { className: 'ob-button', href: '/onboarding/employee' }, 'Add staff')),
    ]);
  }

  ob.wizard({
    steps: [
      {
        title: 'Venue details',
        intro: `Add venues to ${company.company_name}.`,
        render: () => ob.venueEditor(venues, { managers, minimum: 1 }),
      },
      {
        title: 'Check and save',
        intro: 'Go back to change anything that looks wrong.',
        render: () => ob.el('div', {}, venues.map((v) => ob.summary(v.venue_name, [
          ['Address', `${v.address}, ${v.suburb} ${v.state} ${v.post_code}`],
          ['Manager', managers.find((m) => m.value === v.venue_manager_id).label],
          ['Work areas', v.work_areas.join(', ')]]))),
      },
    ],
    submit,
    submitLabel: 'Save',
  });
}());
