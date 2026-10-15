import React, { useMemo } from "react";
import {
  AbsoluteFill, Audio, Img, OffthreadVideo, staticFile, useCurrentFrame,
  useVideoConfig, interpolate,
} from "remotion";

export interface NurseryWord { word: string; start: number; end: number; }
export interface NurseryCast { sprite: string; start: number; end: number; scale?: number; }
export interface NurseryData {
  audio: string;
  title: string;
  words: NurseryWord[];
  characterSprite: string;   // e.g. "characters/sprites/twinkle.png" (tek karakter / varsayılan)
  cast?: NurseryCast[];      // opsiyonel: birden fazla karakter, zamana göre sırayla öne çıkar
  videoSrc?: string;         // opsiyonel: aile montajı arka plan (varsa yıldız sahnesi yerine)
  theme?: "night" | "day";   // opsiyonel: "day" = gündüz/gölet sahnesi (varsayılan "night")
  totalDurationFrames: number;
  fps: number;
  width: number;
  height: number;
}

export const EMPTY_NURSERY: NurseryData = {
  audio: "", title: "", words: [], characterSprite: "characters/sprites/twinkle.png",
  totalDurationFrames: 1, fps: 30, width: 1080, height: 1920,
};

// Kelimeleri satırlara böl: 0.6sn'den büyük boşlukta ya da 6 kelimede yeni satır
function groupLines(words: NurseryWord[]): NurseryWord[][] {
  const lines: NurseryWord[][] = [];
  let cur: NurseryWord[] = [];
  for (let i = 0; i < words.length; i++) {
    const w = words[i];
    if (cur.length > 0) {
      const gap = w.start - cur[cur.length - 1].end;
      if (gap > 0.6 || cur.length >= 6) { lines.push(cur); cur = []; }
    }
    cur.push(w);
  }
  if (cur.length) lines.push(cur);
  return lines;
}

const PondScene: React.FC = () => {
  const frame = useCurrentFrame();
  const bubbles = useMemo(() =>
    Array.from({ length: 22 }, (_, i) => ({
      x: (i * 43) % 100, size: 6 + (i % 4) * 5,
      period: 90 + (i % 5) * 24, phase: (i * 17) % 90,
    })), []);
  return (
    <>
      {bubbles.map((b, i) => {
        const t = ((frame + b.phase) % b.period) / b.period;
        const y = 100 - t * 115;
        const op = Math.sin(t * Math.PI) * 0.55;
        return (
          <div key={i} style={{
            position: "absolute", left: `${b.x}%`, top: `${y}%`,
            width: b.size, height: b.size, borderRadius: "50%",
            background: "rgba(255,255,255,0.55)", opacity: op,
            border: "1px solid rgba(255,255,255,0.7)",
          }} />
        );
      })}
      {/* Gölet kıyısı: alt kısımda yumuşak çim şeridi */}
      <div style={{
        position: "absolute", left: 0, right: 0, bottom: 0, height: "16%",
        background: "linear-gradient(180deg,#3FAE4A 0%,#2E8C3A 100%)",
      }} />
    </>
  );
};

const StarField: React.FC = () => {
  const frame = useCurrentFrame();
  const stars = useMemo(() =>
    Array.from({ length: 60 }, (_, i) => ({
      x: (i * 97) % 100, y: (i * 53) % 70,
      size: 2 + (i % 4) * 2, period: 40 + (i % 5) * 18, phase: (i * 13) % 60,
    })), []);
  return (
    <>
      {stars.map((s, i) => {
        const t = (frame + s.phase) / s.period;
        const op = 0.3 + Math.abs(Math.sin(t * Math.PI)) * 0.7;
        return (
          <div key={i} style={{
            position: "absolute", left: `${s.x}%`, top: `${s.y}%`,
            width: s.size, height: s.size, borderRadius: "50%",
            background: "#FFF8D0", opacity: op,
            boxShadow: `0 0 ${s.size * 2}px #FFE88A`,
          }} />
        );
      })}
    </>
  );
};

export const NurseryMusic: React.FC<{ data: NurseryData }> = ({ data }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const lines = useMemo(() => groupLines(data.words), [data.words]);

  // Aktif satır: içinde bulunulan zamanı kapsayan satır
  let activeLineIdx = lines.findIndex(
    (ln) => t >= ln[0].start - 0.3 && t <= ln[ln.length - 1].end + 0.3);
  if (activeLineIdx === -1) {
    // en yakın gelecek/geçmiş satırı göster
    activeLineIdx = lines.findIndex((ln) => t < ln[0].start);
    if (activeLineIdx === -1) activeLineIdx = lines.length - 1;
  }
  const line = lines[activeLineIdx] ?? [];

  // Twinkle süzülme + parlama + hafif ritim nabzı
  const bob = Math.sin(frame * 0.05) * 24;
  const sway = Math.sin(frame * 0.03) * 12;
  const glowPulse = 0.6 + Math.abs(Math.sin(frame * 0.08)) * 0.4;
  const scalePulse = 1 + Math.sin(frame * 0.16) * 0.03;
  // Osman (2026-10-15): same retention fix as CartoonOverlay — don't hold
  // the title through the critical first ~3s decision window.
  const titleOpacity = interpolate(t, [0, 0.3, 1.5, 2.5], [0, 1, 1, 0.25],
    { extrapolateRight: "clamp" });

  const hasVideo = !!data.videoSrc;

  // Birden fazla karakter varsa: o anki zamanı kapsayan karakteri göster,
  // yoksa en yakın gelecek/geçmiş karakteri, o da yoksa varsayılan sprite.
  let activeSprite = data.characterSprite;
  let activeScale = 1;
  if (data.cast && data.cast.length > 0) {
    const current = data.cast.find((c) => t >= c.start && t <= c.end);
    const chosen = current ?? data.cast.find((c) => t < c.start) ?? data.cast[data.cast.length - 1];
    activeSprite = chosen.sprite;
    activeScale = chosen.scale ?? 1;
  }

  const isDay = data.theme === "day";

  return (
    <AbsoluteFill style={{
      background: isDay
        ? "linear-gradient(180deg,#7FD4F5 0%,#B8ECC8 60%,#DFF6D8 100%)"
        : "linear-gradient(180deg,#0A0E2A 0%,#1A1550 45%,#2A1E6A 100%)",
    }}>
      {data.audio ? <Audio src={staticFile(data.audio)} /> : null}

      {hasVideo ? (
        <>
          {/* Aile montajı arka plan (Seedance klipleri, sessiz) */}
          <AbsoluteFill>
            <OffthreadVideo src={staticFile(data.videoSrc!)} muted
              style={{ width: "100%", height: "100%", objectFit: "cover" }} />
          </AbsoluteFill>
          {/* Sözlerin okunması için altta koyulaştırma */}
          <AbsoluteFill style={{
            background: "linear-gradient(180deg,rgba(0,0,0,0.28) 0%,rgba(0,0,0,0) 22%,rgba(0,0,0,0) 60%,rgba(0,0,0,0.62) 100%)",
          }} />
        </>
      ) : (
        <>
          {isDay ? <PondScene /> : <StarField />}
          <div style={{
            position: "absolute", top: "7%", right: "12%", width: 150, height: 150,
            borderRadius: "50%",
            background: isDay
              ? "radial-gradient(circle at 40% 40%,#FFFDE0,#FFD84A)"
              : "radial-gradient(circle at 40% 40%,#FFF8E0,#FFE9A8)",
            boxShadow: isDay
              ? "0 0 70px #FFE066, 0 0 140px rgba(255,224,102,0.5)"
              : "0 0 60px #FFE9A8, 0 0 120px rgba(255,233,168,0.4)",
          }} />
          <div style={{
            position: "absolute", left: "50%", top: "34%",
            transform: `translate(-50%,-50%) translate(${sway}px,${bob}px) scale(${scalePulse * activeScale})`,
            width: 460, height: 460,
            filter: isDay
              ? `drop-shadow(0 10px 20px rgba(20,60,30,0.35))`
              : `drop-shadow(0 0 ${40 * glowPulse}px rgba(255,220,90,${glowPulse}))`,
          }}>
            <Img src={staticFile(activeSprite)}
                 style={{ width: "100%", height: "100%", objectFit: "contain" }} />
          </div>
        </>
      )}

      {/* Başlık */}
      <div style={{
        position: "absolute", top: "6%", left: 0, right: 0, textAlign: "center",
        fontFamily: "Arial Black, Impact, sans-serif", fontWeight: 900, fontSize: 60,
        color: isDay ? "#1B6E2C" : "#FFE88A", opacity: titleOpacity,
        WebkitTextStroke: isDay ? "4px #FFFFFF" : undefined, paintOrder: "stroke fill",
        textShadow: isDay
          ? "2px 4px 0 rgba(0,0,0,0.25)"
          : "0 0 24px #FFC94A, 3px 3px 0 rgba(0,0,0,0.6)",
        padding: "0 40px",
      }}>
        {data.title}
      </div>

      {/* Karaoke sözleri */}
      <div style={{
        position: "absolute", bottom: "12%", left: 0, right: 0, padding: "0 50px",
        display: "flex", flexWrap: "wrap", justifyContent: "center", alignItems: "center",
        gap: "0 18px",
      }}>
        {line.map((w, i) => {
          const active = t >= w.start && t <= w.end;
          const sung = t > w.end;
          return (
            <span key={i} style={{
              fontFamily: "Arial Black, Impact, sans-serif", fontWeight: 900,
              fontSize: 66, lineHeight: 1.3,
              color: active ? "#FFE23A" : sung ? "#FFFFFF" : "rgba(255,255,255,0.55)",
              transform: active ? "scale(1.18)" : "scale(1)",
              display: "inline-block", transition: "transform 0.08s",
              WebkitTextStroke: "5px #000", paintOrder: "stroke fill",
              textShadow: active ? "0 0 26px #FFC94A" : "none",
            }}>
              {w.word}
            </span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
