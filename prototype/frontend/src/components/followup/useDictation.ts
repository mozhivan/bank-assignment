// Dictation with the browser's own speech recognition (FR-031, NFR-008). Chrome and Edge offer it
// as webkitSpeechRecognition; where neither name exists the Dictate tab isn't shown.
import { useEffect, useRef, useState } from "react";

type RecognitionResult = { isFinal: boolean; 0: { transcript: string } };
type Recognition = {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  start(): void;
  stop(): void;
  onresult: ((event: { resultIndex: number; results: ArrayLike<RecognitionResult> }) => void) | null;
  onend: (() => void) | null;
  onerror: ((event: { error: string }) => void) | null;
};
type RecognitionConstructor = new () => Recognition;

export function speechRecognition(): RecognitionConstructor | null {
  const w = window as unknown as { SpeechRecognition?: RecognitionConstructor; webkitSpeechRecognition?: RecognitionConstructor };
  return w.SpeechRecognition ?? w.webkitSpeechRecognition ?? null;
}

/** `onText` gets each finished phrase. Notes are in English, like everything the assistant reads. */
export function useDictation(onText: (text: string) => void) {
  const [listening, setListening] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const recognition = useRef<Recognition | null>(null);
  const latest = useRef(onText);

  useEffect(() => {
    latest.current = onText;
  });
  useEffect(() => () => recognition.current?.stop(), []);

  const start = () => {
    const Ctor = speechRecognition();
    if (!Ctor) return;
    const rec = new Ctor();
    rec.lang = "en-GB";
    rec.continuous = true;
    rec.interimResults = false;
    rec.onresult = (event) => {
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const result = event.results[i];
        if (result.isFinal) latest.current(result[0].transcript.trim());
      }
    };
    rec.onerror = (event) => setError(event.error);
    rec.onend = () => setListening(false);
    recognition.current = rec;
    setError(null);
    setListening(true);
    rec.start();
  };

  const stop = () => recognition.current?.stop();

  return { supported: speechRecognition() !== null, listening, error, start, stop };
}
