// What Dwight is doing: waiting, searching the transcripts, answering, or shaking his head at an error.
const NEXT = {
  'idle:ask': 'searching',
  'searching:ask': 'searching',
  'answering:ask': 'searching',
  'notfound:ask': 'searching',
  'searching:reply': 'answering',
  'searching:fail': 'notfound',
  'answering:settle': 'idle',
  'notfound:settle': 'idle',
}

export const phaseReducer = (phase, event) => NEXT[`${phase}:${event}`] ?? phase
