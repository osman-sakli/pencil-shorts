import React from "react";
import { AbsoluteFill, Audio, OffthreadVideo, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Word } from "./types";

export interface MusicSegment {
  src: string;        // repo-kökünden yol, ör. assets/music/mystery.mp3
  startFrame: number;
  endFrame: number;
}

export interface OverlayBeat {
  startFrame: number;
  endFrame: number;
  text: string;
  words: Word[];
  name: string;
  color: string;
}

export interface OverlayData {
  videoSrc: string;
  title: string;
  totalDurationFrames: number;
  fps: number;
  width: number;
  height: number;
  beats: OverlayBeat[];
  /** Bölüm parçaları (Part 1/2…): kaynak videonun bu karesinden başla */
  startFrom?: number;
  /** Dikey yerleşim: "cover" (ortadan kırp) | "blurfill" (tam kare + bulanık dolgu) */
  fitMode?: "cover" | "blurfill";
  /** Sahne ruh haline göre arka plan müziği segmentleri */
  music?: MusicSegment[];
}

export const EMPTY_OVERLAY: OverlayData = {
  videoSrc: "out/cartoon.mp4",
  title: "",
  totalDurationFrames: 1,
  fps: 30,
  width: 1080,
  height: 1920,
  beats: [],
};

// Osman (2026-10-15): retention analytics showed viewers dropping at ~3s —
// almost exactly matching the old 80-frame (2.67s) title card hold time.
// Short-form platforms decide "keep watching?" inside the first ~1-2s; a
// lingering title card reads as an intro/ad screen during that window.
// Cut the hold way down (24 frames ≈0.8s) so it registers as a quick label,
// not something blocking the opening hook.
const TITLE_FRAMES = 24;

const TitleCard: React.FC<{ title: string }> = ({ title }) => {
  const frame = useCurrentFrame();
  if (frame > TITLE_FRAMES) return null;
  const opacity = interpolate(frame, [0, 4, TITLE_FRAMES - 6, TITLE_FRAMES], [0, 1, 1, 0]);
  const slide = interpolate(frame, [0, 6], [40, 0], { extrapolateRight: "clamp" });
  return (
    <div style={{
      position: "absolute", top: "10%", left: 0, right: 0,
      display: "flex", justifyContent: "center", opacity,
      transform: `translateY(${slide}px)`,
    }}>
      <div style={{
        fontFamily: "Arial Black, Impact, sans-serif",
        fontWeight: 900, fontSize: 64, color: "#fff", textAlign: "center",
        WebkitTextStroke: "6px #000", paintOrder: "stroke fill",
        padding: "12px 36px", lineHeight: 1.2,
        textShadow: "0 8px 32px rgba(0,0,0,0.5)",
      }}>
        {title}
      </div>
    </div>
  );
};

export const CartoonOverlay: React.FC<{ data: OverlayData }> = ({ data }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;

  if (frame >= data.totalDurationFrames) return null;  // end card kaldırıldı (Osman)

  const MUSIC_SPEECH = 0.13; // konuşma altında
  const MUSIC_GAP = 0.34;    // diyalog aralarında CANLI (Osman: cılız kalmasın)
  const RAMP = 10;           // kenar yumuşatma (kare)

  // Frame konuşma penceresinde mi → kıs; boşlukta → yükselt (yumuşak rampalı)
  const musicVolAt = (absFrame: number): number => {
    let minDist = Infinity;
    for (const b of data.beats) {
      if (absFrame >= b.startFrame && absFrame < b.endFrame) return MUSIC_SPEECH;
      minDist = Math.min(minDist,
        Math.abs(absFrame - b.startFrame), Math.abs(absFrame - b.endFrame));
    }
    const ramp = Math.min(1, minDist / RAMP);
    return MUSIC_SPEECH + (MUSIC_GAP - MUSIC_SPEECH) * ramp;
  };

  return (
    <AbsoluteFill style={{ backgroundColor: "#000" }}>
      {data.fitMode === "blurfill" ? (
        <>
          {/* Bulanık dolgu: tam 16:9 kare ortada GÖRÜNÜR, üst/alt bulanık dolgu
              (Osman: "dikeyde görüntünün tamamı çıksın") */}
          <AbsoluteFill>
            <OffthreadVideo
              src={staticFile(data.videoSrc)}
              startFrom={data.startFrom ?? 0}
              muted
              style={{ width: "100%", height: "100%", objectFit: "cover",
                       filter: "blur(36px) brightness(0.7)", transform: "scale(1.12)" }}
            />
          </AbsoluteFill>
          <AbsoluteFill style={{ justifyContent: "center" }}>
            <OffthreadVideo
              src={staticFile(data.videoSrc)}
              startFrom={data.startFrom ?? 0}
              style={{ width: "100%", height: "auto" }}
            />
          </AbsoluteFill>
        </>
      ) : (
        /* cover: 16:9 master 9:16 tuvale ortadan kırpılarak oturur */
        <OffthreadVideo
          src={staticFile(data.videoSrc)}
          startFrom={data.startFrom ?? 0}
          style={{ width: "100%", height: "100%", objectFit: "cover" }}
        />
      )}

      {/* Sahne ruh haline göre müzik — fade in/out'lu segmentler */}
      {(data.music ?? []).map((m, i) => {
        const segDur = m.endFrame - m.startFrame;
        return (
          <Sequence key={i} from={m.startFrame} durationInFrames={segDur}>
            <Audio
              src={staticFile(m.src)}
              loop
              volume={(f) => {
                const edgeFade = interpolate(f, [0, 20, segDur - 20, segDur],
                  [0, 1, 1, 0],
                  { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
                return musicVolAt(m.startFrame + f) * edgeFade;
              }}
            />
          </Sequence>
        );
      })}

      <TitleCard title={data.title} />
    </AbsoluteFill>
  );
};
