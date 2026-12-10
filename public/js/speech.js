// @ts-check
/** Read the explanation aloud with the browser's own voice. Audio never leaves the device. */

const VOICES = { en: 'en-IN', hi: 'hi-IN', te: 'te-IN' };

export const canSpeak = () => 'speechSynthesis' in window;

/** @returns {boolean} whether something is being read now */
export const speaking = () => canSpeak() && window.speechSynthesis.speaking;

/** Stop reading. */
export function stopSpeaking() {
  if (canSpeak()) window.speechSynthesis.cancel();
}

/**
 * Read text aloud in the given language, preferring a matching installed voice.
 * @param {string} text
 * @param {string} lang
 * @param {() => void} onEnd
 */
export function speak(text, lang, onEnd) {
  stopSpeaking();
  const tag = VOICES[/** @type {'en'} */ (lang)] ?? 'en-IN';
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = tag;
  utterance.rate = 0.95;
  const voice = window.speechSynthesis.getVoices().find((v) => v.lang.replace('_', '-').startsWith(tag.slice(0, 2)));
  if (voice) utterance.voice = voice;
  utterance.onend = onEnd;
  utterance.onerror = onEnd;
  window.speechSynthesis.speak(utterance);
}
