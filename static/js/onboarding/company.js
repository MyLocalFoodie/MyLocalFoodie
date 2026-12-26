/* Register a company, its administrator and, optionally, its venues. */
(function () {
  'use strict';

  const ob = window.Onboarding;
  const company = {};
  const admin = {};
  const office = {};
  const venues = [];
  const { checks } = ob;

  const steps = [
    {
      title: 'Company details',
      intro: 'Tell us about the company. This takes about 5 minutes.',
      render: () => ob.fields(company, [
        { name: 'company_name', label: 'Company name', minLength: 2, maxLength: 80, wide: true, autocomplete: 'organization' },
        { name: 'director_name', label: "Director's name", minLength: 2, maxLength: 100, wide: true },
        { name: 'acn', label: 'ACN', hint: 'For example, 004 085 616', check: checks.acn, wide: true },
      ]),
    },
    {
      title: 'Administrator',
      intro: 'This person can sign in straight away and add venues and staff.',
      render: () => ob.fields(admin, [
        { name: 'first_name', label: 'First name', maxLength: 50, autocomplete: 'given-name' },
        { name: 'last_name', label: 'Last name', maxLength: 49, autocomplete: 'family-name' },
        { name: 'email', label: 'Work email', type: 'email', autocomplete: 'email' },
        { name: 'phone', label: 'Phone', type: 'tel', check: checks.phone, autocomplete: 'tel' },
        {
          name: 'password', label: 'Password', type: 'password', check: checks.password, wide: true, autocomplete: 'new-password',
          hint: '12 or more characters with upper and lower case letters, a number and a symbol',
        },
      ]),
    },
    {
      title: 'Head office',
      intro: 'We set up the head office as the first venue.',
      render: () => ob.fields(office, [
        ...ob.addressFields(),
        { name: 'phone', label: 'Head office phone', type: 'tel', check: checks.phone, required: false },
        { name: 'email', label: 'Head office email', type: 'email', required: false },
      ]),
    },
    {
      title: 'Venues',
      intro: 'Add the restaurants, bars or outlets you run. You can skip this and add them later.',
      render: () => ob.venueEditor(venues, { minimum: 0 }),
    },
    {
      title: 'Check and register',
      intro: 'Go back to change anything that looks wrong.',
      render: () => ob.el('div', {},
        ob.summary('Company', [['Name', company.company_name], ['Director', company.director_name], ['ACN', company.acn]]),
        ob.summary('Administrator', [['Name', `${admin.first_name} ${admin.last_name}`], ['Email', admin.email], ['Phone', admin.phone]]),
        ob.summary('Head office', [
          ['Address', `${office.address}, ${office.suburb} ${office.state} ${office.post_code}`],
          ['Phone', office.phone || admin.phone], ['Email', office.email || admin.email]]),
        venues.map((v) => ob.summary(v.venue_name, [
          ['Address', `${v.address}, ${v.suburb} ${v.state} ${v.post_code}`], ['Work areas', v.work_areas.join(', ')]]))),
    },
  ];

  /* The company exists by now, so a venue problem is reported here instead of re-registering. */
  function showDone(result, problem) {
    const retry = problem ? ob.el('button', {
      type: 'button',
      className: 'ob-button ob-button--plain',
      async onclick(event) { event.target.disabled = true; await addVenues(result); },
    }, 'Try again') : null;
    ob.page({ title: 'Company registered', intro: 'Write down the payroll ID. You sign in with it, or with your work email.' }, [
      problem ? ob.el('p', { className: 'ob-message', role: 'alert' }, `${problem} Try again, or sign in and add it from the venue page.`) : null,
      ob.summary(result.company_name, [['Payroll ID', result.admin_payroll_id], ['Work email', result.admin_email], ['Company ID', result.company_id]]),
      ob.el('div', { className: 'ob-actions' }, retry, ob.el('a', { className: 'ob-button', href: ob.loginUrl }, 'Sign in')),
    ].filter(Boolean));
  }

  async function addVenues(result) {
    let problem;
    try {
      await ob.saveVenues(venues, {
        company_id: result.company_id, managerId: result.admin_linking_id, token: result.jwt_token,
      });
    } catch (error) {
      problem = error.message;
    }
    showDone(result, problem);
  }

  async function submit() {
    const result = await ob.api('company', {
      body: {
        ...company,
        admin_user: admin,
        head_office: { ...ob.pickAddress(office), contact: { phone: office.phone || '', email: office.email || '' } },
      },
    });
    await addVenues(result);
  }

  ob.wizard({ steps, submit, submitLabel: 'Register company' });
}());
