import { useCallback, useEffect, useRef, useState } from "react";
import { useSession } from "./App.jsx";
import {
  createCalibrationTracker,
  prepareChunks,
  prepareTtsChunks,
  selectVoice,
  wordsOf,
} from "./speechText.js";

export { wordsOf };

const RATE = 0.85; // a little slower than normal, for children

// Shared calibration tracker across speech sessions to remember voice speeds
const calibrationTracker = createCalibrationTracker();

export function useSpeaker() {
  const [at, setAt] = useState(null);       // { id, word } while something is being read
  const [failed, setFailed] = useState(false);
  const run = useRef(0);                    // events from an older, cancelled reading are ignored
  const timers = useRef([]);
  const activeUtterances = useRef([]);      // keeps utterances alive in memory so events fire
  const watchdogRef = useRef(null);
  const audioRef = useRef(null);
  const voicesWaitCleanupRef = useRef(null);

  let session = null;
  try {
    session = useSession()?.session;
  } catch {
    // If rendered outside session provider
  }
  const onlineTtsEnabled = session ? session.online_tts !== false : true;

  const clearTimers = () => {
    timers.current.forEach(clearTimeout);
    timers.current = [];
  };

  const cleanupAudio = () => {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.onended = null;
      audioRef.current.onerror = null;
      audioRef.current.onloadedmetadata = null;
      audioRef.current.removeAttribute("src");
      audioRef.current.load();
    }
  };

  const stop = useCallback(() => {
    run.current += 1;
    clearTimers();
    if (voicesWaitCleanupRef.current) {
      voicesWaitCleanupRef.current();
      voicesWaitCleanupRef.current = null;
    }
    if (watchdogRef.current) {
      clearTimeout(watchdogRef.current);
      watchdogRef.current = null;
    }
    activeUtterances.current = [];
    cleanupAudio();
    if ("speechSynthesis" in window) {
      if (window.speechSynthesis.speaking || window.speechSynthesis.pending) {
        window.speechSynthesis.cancel();
      }
    }
    setAt(null);
  }, []);

  useEffect(() => stop, [stop]);

  // Pre-load voices on mount if browser loads them lazily
  useEffect(() => {
    if ("speechSynthesis" in window) {
      window.speechSynthesis.getVoices();
    }
    if (typeof Audio !== "undefined" && !audioRef.current) {
      audioRef.current = new Audio();
    }
  }, []);

  const playSilentFallback = useCallback(
    (segments, isLive) => {
      setFailed(true);
      clearTimers();
      const allWordSteps = [];
      for (const seg of segments) {
        const chunks = prepareChunks(seg.text, seg.lang, seg.id, RATE);
        for (const chunk of chunks) {
          for (const we of chunk.wordEstimates) {
            allWordSteps.push({ id: seg.id, word: we.wordIndex, duration: we.duration });
          }
        }
      }
      if (allWordSteps.length === 0) {
        setAt(null);
        return;
      }
      setAt({ id: allWordSteps[0].id, word: allWordSteps[0].word });
      let delay = 0;
      for (let s = 1; s < allWordSteps.length; s++) {
        delay += allWordSteps[s - 1].duration;
        const step = allWordSteps[s];
        timers.current.push(
          setTimeout(() => {
            if (!isLive()) return;
            setAt({ id: step.id, word: step.word });
          }, delay)
        );
      }
      delay += allWordSteps[allWordSteps.length - 1].duration;
      timers.current.push(
        setTimeout(() => {
          if (!isLive()) return;
          setAt(null);
        }, delay)
      );
    },
    []
  );

  // segments: [{ id, text, lang }] read one after another
  const speak = useCallback(
    (segments) => {
      stop();
      if (!segments || segments.length === 0) {
        setAt(null);
        return;
      }

      const mine = run.current;
      const isLive = () => run.current === mine;

      // 1. Show reading state immediately on click (before onstart)
      setAt({ id: segments[0].id, word: 0 });

      const getVoicesWithWait = (onDone) => {
        if (!("speechSynthesis" in window)) {
          onDone([]);
          return;
        }
        const initial = window.speechSynthesis.getVoices() || [];
        if (initial.length > 0) {
          onDone(initial);
          return;
        }

        let timer = null;
        const onVoicesChanged = () => {
          cleanup();
          if (!isLive()) return;
          onDone(window.speechSynthesis.getVoices() || []);
        };

        const cleanup = () => {
          if (timer) {
            clearTimeout(timer);
            timer = null;
          }
          if (window.speechSynthesis.removeEventListener) {
            window.speechSynthesis.removeEventListener("voiceschanged", onVoicesChanged);
          } else {
            window.speechSynthesis.onvoiceschanged = null;
          }
          voicesWaitCleanupRef.current = null;
        };

        voicesWaitCleanupRef.current = cleanup;

        if (window.speechSynthesis.addEventListener) {
          window.speechSynthesis.addEventListener("voiceschanged", onVoicesChanged);
        } else {
          window.speechSynthesis.onvoiceschanged = onVoicesChanged;
        }

        timer = setTimeout(() => {
          cleanup();
          if (!isLive()) return;
          onDone(window.speechSynthesis.getVoices() || []);
        }, 1000);
        timers.current.push(timer);
      };

      getVoicesWithWait((voices) => {
        if (!isLive()) return;

        // Check whether device voices are available for all segments
        let hasMissingVoice = false;
        const queuedItems = [];

        for (const seg of segments) {
          const voice = selectVoice(voices, seg.lang);
          if (!voice) {
            hasMissingVoice = true;
            break;
          }
          const chunks = prepareChunks(seg.text, seg.lang, seg.id, RATE);
          for (const chunk of chunks) {
            queuedItems.push({ chunk, voice, segment: seg });
          }
        }

        // If device has no voice for this language:
        // Check if online TTS is enabled
        if (hasMissingVoice) {
          if (!onlineTtsEnabled) {
            playSilentFallback(segments, isLive);
            return;
          }

          // Online TTS path using /api/tts/
          const ttsChunks = prepareTtsChunks(segments, RATE, 200);
          if (ttsChunks.length === 0) {
            setAt(null);
            return;
          }

          if (!audioRef.current && typeof Audio !== "undefined") {
            audioRef.current = new Audio();
          }
          const audio = audioRef.current;
          if (!audio) {
            playSilentFallback(segments, isLive);
            return;
          }

          const handleOnlineFailure = () => {
            if (!isLive()) return;
            cleanupAudio();
            playSilentFallback(segments, isLive);
          };

          const urlForChunk = (c) =>
            `/api/tts/?lang=${encodeURIComponent(c.lang)}&text=${encodeURIComponent(c.spokenText)}`;

          let chunkIdx = 0;

          const playOnlineChunk = (index) => {
            if (!isLive()) return;
            if (index >= ttsChunks.length) {
              setAt(null);
              return;
            }
            chunkIdx = index;
            const chunk = ttsChunks[index];
            const firstWord = chunk.wordEstimates[0]?.wordIndex ?? 0;
            setAt({ id: chunk.segmentId, word: firstWord });

            // Preload next chunk
            if (index + 1 < ttsChunks.length) {
              const preloader = new Audio();
              preloader.preload = "auto";
              preloader.src = urlForChunk(ttsChunks[index + 1]);
            }

            audio.onended = null;
            audio.onerror = null;
            audio.onloadedmetadata = null;

            const scheduleTimers = () => {
              clearTimers();
              const realDurationMs =
                audio.duration && !isNaN(audio.duration) && audio.duration > 0
                  ? audio.duration * 1000
                  : chunk.totalEstimatedMs;
              const ratio = chunk.totalEstimatedMs > 0 ? realDurationMs / chunk.totalEstimatedMs : 1.0;

              let delay = 0;
              for (let w = 1; w < chunk.wordEstimates.length; w++) {
                delay += chunk.wordEstimates[w - 1].duration * ratio;
                const targetWord = chunk.wordEstimates[w].wordIndex;
                timers.current.push(
                  setTimeout(() => {
                    if (!isLive()) return;
                    setAt({ id: chunk.segmentId, word: targetWord });
                  }, delay)
                );
              }
            };

            audio.onloadedmetadata = () => {
              if (!isLive()) return;
              scheduleTimers();
            };

            audio.onended = () => {
              if (!isLive()) return;
              clearTimers();
              playOnlineChunk(index + 1);
            };

            audio.onerror = () => {
              handleOnlineFailure();
            };

            audio.src = urlForChunk(chunk);
            scheduleTimers(); // Schedule initial estimate while metadata loads
            audio.play().catch((err) => {
              if (!isLive()) return;
              // Ignore abort errors from intentional pause/change
              if (err.name === "AbortError") return;
              handleOnlineFailure();
            });
          };

          setFailed(false);
          playOnlineChunk(0);
          return;
        }

        // Device voice synthesis path
        setFailed(false);

        if (queuedItems.length === 0) {
          setAt(null);
          return;
        }

        if (window.speechSynthesis.speaking || window.speechSynthesis.pending) {
          window.speechSynthesis.cancel();
        }

        watchdogRef.current = setTimeout(() => {
          if (!isLive()) return;
          stop();
          setFailed(true);
        }, 5000);

        const utterances = [];
        activeUtterances.current = utterances;

        queuedItems.forEach((item, idx) => {
          const { chunk, voice, segment } = item;
          const u = new SpeechSynthesisUtterance(chunk.spokenText);
          if (voice) {
            u.voice = voice;
            u.lang = voice.lang || segment.lang;
          } else {
            u.lang = segment.lang;
          }
          u.rate = RATE;
          utterances.push(u);

          let hasBoundaries = false;
          let maxWordIndex = chunk.startWordIndex;
          let startTime = 0;

          u.onstart = () => {
            if (!isLive()) return;
            if (watchdogRef.current) {
              clearTimeout(watchdogRef.current);
              watchdogRef.current = null;
            }
            startTime = performance.now();
            clearTimers();

            setAt({ id: chunk.segmentId, word: chunk.startWordIndex });

            const voiceName = voice ? voice.name : "";
            const cal = calibrationTracker.getCalibration(voiceName);
            let delay = 0;
            for (let w = 1; w < chunk.wordEstimates.length; w++) {
              delay += chunk.wordEstimates[w - 1].duration * cal;
              const targetWord = chunk.wordEstimates[w].wordIndex;
              timers.current.push(
                setTimeout(() => {
                  if (!isLive() || hasBoundaries) return;
                  setAt({ id: chunk.segmentId, word: targetWord });
                }, delay)
              );
            }
          };

          u.onboundary = (e) => {
            if (!isLive() || (e.name && e.name !== "word")) return;
            hasBoundaries = true;
            clearTimers();

            const charIdx = Math.min(e.charIndex, chunk.charToWordIndex.length - 1);
            const targetWord = chunk.charToWordIndex[charIdx];
            if (targetWord !== undefined && targetWord >= maxWordIndex) {
              maxWordIndex = targetWord;
              setAt({ id: chunk.segmentId, word: targetWord });
            }
          };

          u.onend = () => {
            if (!isLive()) return;
            clearTimers();
            if (voice && startTime > 0) {
              const actualMs = performance.now() - startTime;
              calibrationTracker.update(voice.name, actualMs, chunk.totalEstimatedMs);
            }
            if (idx === queuedItems.length - 1) {
              setAt(null);
              activeUtterances.current = [];
            }
          };

          u.onerror = (e) => {
            if (!isLive()) return;
            if (watchdogRef.current) {
              clearTimeout(watchdogRef.current);
              watchdogRef.current = null;
            }
            if (e.error === "canceled" || e.error === "interrupted") {
              stop();
              return;
            }
            stop();
            setFailed(true);
          };

          window.speechSynthesis.speak(u);
        });
      });
    },
    [stop, onlineTtsEnabled, playSilentFallback]
  );

  return { at, failed, speak, stop };
}
