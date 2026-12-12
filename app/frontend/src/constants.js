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
    'AskDwight is an unofficial fan project. It is not affiliated with, endorsed by or connected to The Office, its creators, its production companies or its broadcaster in any way.',
    'It was made for educational and entertainment purposes only. Using it is free and nothing from the show is sold. The optional tip button in the sidebar (Buy Me a Coffee) is a voluntary tip for the developer, not a charge for using the app and not payment for the show or its content.',
    'The show, its characters and its scripts belong to their respective owners. Scenes shown under Sources are quoted from the transcripts to explain each answer. Answers are written by an AI model, so they can be wrong.',
    'Since the model only ever saw people talking to Dwight in The Office, it can hallucinate that whoever is talking to it is someone from the show. When I banter with it, it has taken me for Jim.',
    'I count visits: when, how long the page was on screen, which site or link sent you, and what kind of device. No cookies are used for this, no IP address is stored with it, and the records are deleted after 90 days.',
    'The model learned from raw transcripts, so it can say offensive things. I added a word filter, but it won\'t catch everything. Anything he says is the model talking, not me and not the show.',
  ],
  accept: 'I understand',
}

// Links in the sidebar footer, under the tip button.
export const GITHUB_URL = 'https://github.com/tabspacecoder/dwight-ai'
export const ABOUT_URL = 'https://mugunthjc.dev'
