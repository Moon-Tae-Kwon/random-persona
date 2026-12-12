// Error types named after their Python counterparts (the CLI prints "<name>: <message>").
export class ValueError extends Error {
  constructor(message) {
    super(message);
    this.name = 'ValueError';
  }
}

export class SamplingError extends Error {
  constructor(message) {
    super(message);
    this.name = 'SamplingError';
  }
}
