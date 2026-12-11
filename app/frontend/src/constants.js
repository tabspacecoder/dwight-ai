export const APP_NAME = 'AskDwight'
export const TAGLINE = 'Office transcripts'
export const DISCLAIMER = 'Answers come from a fine-tuned model and can be wrong. Check the sources.'
export const SUGGESTIONS = [
  'What kind of bear is best?',
  'What does one Schrute Buck get you?',
  'Where do you keep your Dundies?',
  'Have you shunned Andy Bernard?',
]
export const STATUS_PHRASES = ['At my desk', 'In a meeting', 'Gone to lunch', 'Printer is jammed']
export const POKE_LINES = [
  'Ask away.',
  'Mandatory fun starts now.',
  'This meeting could have been an email.',
  'Please do not touch the thermostat.',
  'Who took my lunch from the fridge?',
  'Back in five minutes.',
]

export const pokeLine = (count) => POKE_LINES[count % POKE_LINES.length]
