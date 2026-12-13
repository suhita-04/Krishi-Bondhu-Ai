// Read advice aloud with the browser's speech synthesis (works offline on most Android phones).
import { getLang, t } from './i18n.js';
import { toast } from './ui.js';

let speaking = false;

function voicesReady() {
  return new Promise((resolve) => {
    const v = window.speechSynthesis.getVoices();
    if (v.length) return resolve(v);
    const timer = setTimeout(() => resolve(window.speechSynthesis.getVoices()), 1200);
    window.speechSynthesis.onvoiceschanged = () => { clearTimeout(timer); resolve(window.speechSynthesis.getVoices()); };
  });
}

export function isSpeaking() { return speaking; }

export function stopSpeaking() {
  if ('speechSynthesis' in window) window.speechSynthesis.cancel();
  speaking = false;
}

/** Speak a list of sentences. onEnd is called when finished or stopped. */
export async function speak(sentences, onEnd) {
  if (!('speechSynthesis' in window)) { toast(t('speechUnsupported'), 'error'); onEnd?.(); return; }
  stopSpeaking();
  const lang = getLang();
  const voices = await voicesReady();
  const wanted = lang === 'bn' ? ['bn-BD', 'bn-IN', 'bn'] : ['en-IN', 'en-GB', 'en-US', 'en'];
  const voice = wanted.map((w) => voices.find((v) => v.lang?.toLowerCase().startsWith(w.toLowerCase()))).find(Boolean);
  if (lang === 'bn' && !voice) { toast(t('noBanglaVoice'), 'error', 6000); onEnd?.(); return; }

  speaking = true;
  const parts = sentences.filter(Boolean);
  parts.forEach((text, i) => {
    const u = new SpeechSynthesisUtterance(text);
    u.lang = voice?.lang || (lang === 'bn' ? 'bn-BD' : 'en-IN');
    if (voice) u.voice = voice;
    u.rate = 0.92;
    if (i === parts.length - 1) u.onend = u.onerror = () => { speaking = false; onEnd?.(); };
    window.speechSynthesis.speak(u);
  });
}
