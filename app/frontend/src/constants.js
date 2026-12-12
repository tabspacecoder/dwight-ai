export const APP_NAME = 'AskDwight'
export const TAGLINE = 'Office transcripts'
export const DISCLAIMER = 'Answers come from a fine-tuned model and can be wrong. Check the sources.'
export const SUGGESTIONS = [
  'What kind of bear is best?',
  'What does one Schrute Buck get you?',
  'Where do you keep your Dundies?',
  'Have you shunned Andy Bernard?',
]
export const POKE_LINES = [
  'Ask away.',
  'Mandatory fun starts now.',
  'This meeting could have been an email.',
  'Please do not touch the thermostat.',
  'Who took my lunch from the fridge?',
  'Back in five minutes.',
]

export const pokeLine = (count) => POKE_LINES[count % POKE_LINES.length]

export const NOTICE = {
  title: 'Before you start',
  points: [
    'This is a free, unofficial fan project for learning and fun, with no link to The Office or anyone who makes or airs it. The show, its characters and its scripts belong to their owners. Tips are optional and go to me, the developer.',
    'An AI writes the answers, so they can be wrong. Check them against the scenes quoted under Sources. It may also take you for someone from the show (it has taken me for Jim).',
    'It learned from raw transcripts and can say offensive things that my word filter misses. That is the model talking, not me or the show.',
    'Privacy: your chats are saved in this browser. What you type is also sent to the server and logged, so leave out personal details. We count visits without cookies, including the site you came from, your device and your rough location.',
  ],
  accept: 'I understand',
}

// Links in the sidebar footer, under the tip button.
export const GITHUB_URL = 'https://github.com/tabspacecoder/dwight-ai'
export const ABOUT_URL = 'https://mugunthjc.dev'
