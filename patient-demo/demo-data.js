/* Fictional patient portal: the made-up practice and its made-up people.
   Nothing here is a real person, a real record or medical information.
   A withheld result and another person's result carry no values on purpose:
   a portal never sends them to the reader's browser, and neither does this page. */
(function (root) {
  'use strict';
  var DATA = {
    practice: { name: 'Harbor Street Practice', clinician: 'Dr. John Smith, MD' },
    people: {
      alex:   { id: 'alex',   name: 'Alex Sample',   role: 'patient' },
      morgan: { id: 'morgan', name: 'Morgan Sample', role: 'guardian', of: 'alex', covers: ['notes', 'appointments'] },
      casey:  { id: 'casey',  name: 'Casey Example', role: 'patient' }
    },
    results: [
      { id: 'r-a1c', patient: 'alex', name: 'Hemoglobin A1c', status: 'released', daysAgo: 3,
        value: '5.4%', range: 'below 5.7%', reading: 'In the usual range',
        releasedBy: 'Dr. John Smith, MD',
        explanation: [
          'This test shows your average blood sugar over about three months.',
          'Your result is in the range the lab lists as usual. Nothing in your plan changes.',
          'We will check it again at your next yearly visit.'
        ] },
      { id: 'r-thyroid', patient: 'alex', name: 'Thyroid panel', status: 'withheld', daysAgo: 1 },
      { id: 'r-casey', patient: 'casey', name: 'A result in another chart', status: 'released', daysAgo: 5 }
    ],
    notes: [
      { id: 'n-checkup', patient: 'alex', title: 'Visit summary: yearly check-up', daysAgo: 6,
        signedBy: 'Dr. John Smith, MD',
        body: [
          'You came in for your yearly check-up. You said you feel well.',
          'We talked about sleep, walking most days and your work schedule.',
          'We ordered two blood tests. One has been released to you. The other is still being reviewed.',
          'Come back in one year, or sooner if something changes.'
        ] },
      { id: 'n-casey', patient: 'casey', title: 'A note in another chart', daysAgo: 9, signedBy: '', body: [] }
    ],
    messages: [
      { id: 'm-released', patient: 'alex', from: 'practice', daysAgo: 3,
        text: 'Your Hemoglobin A1c result has been released to your portal. Dr. Smith added a short explanation.' }
    ],
    presets: [
      { id: 'p-question', text: 'I have a question about my released result. Could someone call me?' },
      { id: 'p-summary',  text: 'I read my visit summary. Thank you.' },
      { id: 'p-form',     text: 'Could you send me the form for my employer?' }
    ],
    openings: [
      { id: 'o-1', daysAhead: 6,  time: '9:20 AM',  kind: 'Follow-up visit, 20 minutes', withWhom: 'Dr. John Smith, MD' },
      { id: 'o-2', daysAhead: 8,  time: '2:40 PM',  kind: 'Follow-up visit, 20 minutes', withWhom: 'Dr. John Smith, MD' },
      { id: 'o-3', daysAhead: 13, time: '10:00 AM', kind: 'Follow-up visit, 20 minutes', withWhom: 'Dr. John Smith, MD' }
    ]
  };
  if (typeof module !== 'undefined' && module.exports) { module.exports = DATA; } else { root.PD_DATA = DATA; }
})(typeof self !== 'undefined' ? self : this);
