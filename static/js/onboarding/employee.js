/* Add a staff member to one of the signed-in manager's venues. */
(async function () {
  'use strict';

  const ob = window.Onboarding;
  const { checks } = ob;
  const DEPARTMENTS = {
    admin_roles: 'Administration', boh_roles: 'Back of house', foh_roles: 'Front of house', gsh_roles: 'Guest services and housekeeping',
  };
  const choices = (values) => values.map((value) => ({ value, label: value.charAt(0).toUpperCase() + value.slice(1) }));
  const today = new Date().toLocaleDateString('en-CA'); // YYYY-MM-DD in local time

  const placement = {};
  const personal = {};
  const employment = {};
  const kin = {};
  const leave = {};
  const toDate = {};
  const access = {};
  let company;
  let venues;
  let roles;
  let workAreas = [];
  let loadingAreas = false;

  try {
    const [companies, mapping] = await Promise.all([ob.api('companies'), ob.api('roles')]);
    [company] = companies;
    if (!company) throw new Error("Your account isn't linked to a registered company.");
    venues = await ob.api(`venues?company_id=${encodeURIComponent(company.company_id)}`);
    if (!venues.length) throw new Error('Add a venue before adding staff.');
    roles = Object.entries(mapping).flatMap(([department, levels]) => Object.entries(levels).map(([level, list]) => ({
      label: `${DEPARTMENTS[department] || department}: ${level}`,
      options: list.map((r) => ({ value: r.role_id, label: r.role })),
    })));
  } catch (error) {
    ob.showError(error);
    return;
  }

  function renderPlacement() {
    const holder = ob.el('div');
    const draw = () => holder.replaceChildren(ob.fields(placement, [
      {
        name: 'venue_id', label: 'Venue', wide: true,
        options: venues.map((v) => ({ value: v.venue_id, label: v.venue_name })),
        onchange: loadAreas,
      },
      // Always shown and required, so nobody can move on before the choices have loaded
      {
        name: 'work_area_id', label: 'Work area', wide: true,
        hint: loadingAreas ? 'Loading work areas…' : (!workAreas.length && 'Choose a venue first') || undefined,
        options: workAreas.map((a) => ({ value: a.work_area_id, label: a.work_area_name })),
      },
      { name: 'role_id', label: 'Role', wide: true, options: roles },
    ]));
    async function loadAreas(venueId) {
      placement.work_area_id = '';
      workAreas = [];
      let problem = '';
      loadingAreas = Boolean(venueId);
      draw();
      if (venueId) {
        try {
          const loaded = await ob.api(`work-areas?venue_id=${encodeURIComponent(venueId)}`);
          if (placement.venue_id !== venueId) return; // a newer choice is loading
          workAreas = loaded;
          if (!loaded.length) problem = 'This venue has no work areas.';
        } catch (error) {
          problem = error.message;
        }
      }
      loadingAreas = false;
      if (problem) placement.venue_id = '';
      draw();
      if (problem) holder.prepend(ob.el('p', { className: 'ob-message', role: 'alert' }, problem));
    }
    draw();
    return holder;
  }

  function renderEmployment() {
    const holder = ob.el('div');
    const draw = () => holder.replaceChildren(
      ob.fields(employment, [
        { name: 'hired_date', label: 'Hired date', type: 'date' },
        { name: 'employment_type', label: 'Employment type', options: choices(['full time', 'part time', 'casual']) },
        { name: 'pay_type', label: 'Pay type', options: choices(['hourly', 'salary']), onchange: draw },
        ...(employment.pay_type === 'hourly' ? [{ name: 'hourly_rate', label: 'Hourly rate ($)', type: 'number', min: 0, check: checks.positive }] : []),
        ...(employment.pay_type === 'salary' ? [{ name: 'annual_salary', label: 'Annual salary ($)', type: 'number', min: 0, check: checks.positive }] : []),
      ]),
    );
    draw();
    const number = (name, label) => ({ name, label, type: 'number', min: 0, required: false });
    return ob.el('div', {}, holder,
      ob.el('details', { className: 'ob-panel' },
        ob.el('summary', {}, 'Already working here? Add existing balances'),
        ob.fields(toDate, [
          number('days_employed', 'Days employed'), number('unpaid_leave', 'Unpaid leave (hours)'),
          number('salary_ytd', 'Pay this year ($)'), number('tax_withheld_ytd', 'Tax withheld this year ($)')]),
        ob.fields(leave, [
          number('holiday_accrued', 'Holiday accrued (hours)'), number('holiday_taken', 'Holiday taken (hours)'),
          number('sick_accrued', 'Sick leave accrued (hours)'), number('sick_taken', 'Sick leave taken (hours)')])));
  }

  const labelFor = (options, value) => options.flatMap((o) => o.options || o).find((o) => o.value === value).label;
  const day = (value) => value.split('-').reverse().join('/');
  const numbers = (values) => Object.fromEntries(Object.entries(values).filter(([, v]) => v !== '').map(([k, v]) => [k, Number(v)]));

  async function submit() {
    const result = await ob.api('employee', {
      body: {
        company_id: company.company_id,
        ...placement,
        personal,
        employment,
        next_of_kin: kin,
        leave_balances: numbers(leave),
        employment_to_date: numbers(toDate),
        temporary_password: access.password,
      },
    });
    ob.page({ title: 'Staff member added', intro: 'Give them their payroll ID and temporary password so they can sign in.' }, [
      ob.summary(`${result.first_name} ${result.last_name}`, [
        ['Payroll ID', result.payroll_id], ['Role', result.role_name], ['Work email', result.work_email], ['Linking ID', result.linking_id]]),
      ob.el('div', { className: 'ob-actions' },
        ob.el('a', { className: 'ob-button', href: `/job-descriptions/${encodeURIComponent(placement.role_id)}` }, 'Job description'),
        ob.el('a', { className: 'ob-button', href: '/onboarding/employee' }, 'Add another')),
    ]);
  }

  ob.wizard({
    steps: [
      { title: 'Venue and role', intro: `Where will they work at ${company.company_name}?`, render: renderPlacement },
      {
        title: 'Personal details',
        intro: 'We create their payroll ID and work email when you save.',
        render: () => ob.el('div', {},
          ob.fields(personal, [
            { name: 'first_name', label: 'First name', maxLength: 50 },
            { name: 'last_name', label: 'Last name', maxLength: 50 },
            { name: 'preferred_name', label: 'Preferred name', maxLength: 50, required: false },
            { name: 'date_of_birth', label: 'Date of birth', type: 'date', max: today },
            { name: 'personal_contact', label: 'Phone', type: 'tel', check: checks.phone, wide: true },
            ...ob.addressFields(),
          ])),
      },
      { title: 'Employment', render: renderEmployment },
      {
        title: 'Next of kin and sign-in',
        render: () => ob.el('div', {},
          ob.fields(kin, [
            { name: 'name', label: 'Next of kin' },
            { name: 'relationship', label: 'Relationship', options: choices(['spouse', 'partner', 'parent', 'child', 'sibling', 'friend', 'other']) },
            { name: 'contact', label: 'Next of kin phone', type: 'tel', check: checks.phone, wide: true },
          ]),
          ob.fields(access, [{
            name: 'password', label: 'Temporary password', type: 'password', check: checks.password, wide: true, autocomplete: 'new-password',
            hint: '12 or more characters with upper and lower case letters, a number and a symbol',
          }])),
      },
      {
        title: 'Check and save',
        intro: 'Go back to change anything that looks wrong.',
        render: () => ob.el('div', {},
          ob.summary('Work', [
            ['Venue', venues.find((v) => v.venue_id === placement.venue_id).venue_name],
            ['Work area', workAreas.find((a) => a.work_area_id === placement.work_area_id).work_area_name],
            ['Role', labelFor(roles, placement.role_id)], ['Hired', day(employment.hired_date)],
            ['Type', employment.employment_type],
            ['Pay', employment.pay_type === 'hourly' ? `$${employment.hourly_rate} an hour` : `$${employment.annual_salary} a year`]]),
          ob.summary('Personal', [
            ['Name', `${personal.first_name} ${personal.last_name}`], ['Date of birth', day(personal.date_of_birth)],
            ['Phone', personal.personal_contact],
            ['Address', `${personal.address}, ${personal.suburb} ${personal.state} ${personal.post_code}`],
            ['Next of kin', `${kin.name} (${kin.relationship}), ${kin.contact}`]])),
      },
    ],
    submit,
    submitLabel: 'Add staff member',
  });
}());
