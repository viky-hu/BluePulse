"use client";

import { useId, useLayoutEffect, useRef, useState } from "react";
import { useGSAP } from "@gsap/react";
import { gsap } from "gsap";
import { CustomEase } from "gsap/CustomEase";
import { DrawSVGPlugin } from "gsap/DrawSVGPlugin";
import { FloatingCanvas } from "./FloatingCanvas";
import { GreenCanvas, getGreenCornerPaths } from "./GreenCanvas";
import { IntroBrandBar } from "./IntroBrandBar";
import { LatestReportTitle } from "./LatestReportTitle";
import { createReportTechText } from "./report-tech-text";
import { LogoMark } from "./LogoMark";
import { ReportLine } from "./ReportLine";
import { ScrollCueButton } from "./ScrollCueButton";
import { WhitePaper } from "./WhitePaper";
import type { MainSceneRefs } from "../home/MainScene";
import { readMainSceneGeometry } from "./main-scene-geometry";
import type { WhitePaperArticle } from "./white-paper-data";
import {
  calculateBrandGeometry,
  calculatePanelGeometry,
  calculateCueGeometry,
  calculateReportGeometry,
  INTRO_COLORS,
  INTRO_COPY,
  INTRO_SEQUENCE,
  INTRO_TIMING,
  type IntroPhase,
  type PanelGeometry,
  type ReportGeometry,
} from "./intro-config";
import {
  calculateWhitePaperLayout,
  getWhitePaperStapleGeometry,
  type WhitePaperId,
  type WhitePaperLayoutSet,
} from "./white-paper-config";
import styles from "./intro.module.css";

gsap.registerPlugin(CustomEase, DrawSVGPlugin, useGSAP);

const INITIAL_GEOMETRY = calculatePanelGeometry(1440, 900);
const INITIAL_REPORT_GEOMETRY = calculateReportGeometry(1440, 900);
const INITIAL_WHITE_PAPER_LAYOUT = calculateWhitePaperLayout(
  1440,
  900,
  INITIAL_GEOMETRY,
);
const CURTAIN_EXIT_EASE_PATH =
  "M0,0 C0.04,0.12 0.08,0.48 0.2,0.78 C0.36,0.95 0.7,0.995 1,1";
const REPORT_FLUID_EASE_PATH =
  "M0,0 C0.06,0.55 0.16,0.84 0.35,0.95 C0.58,0.995 0.84,1 1,1";
const REPORT_TITLE_SPLIT_EASE_PATH =
  "M0,0 C0.05,0.48 0.16,0.72 0.36,0.86 C0.56,0.96 0.8,0.995 1,1";
const REPORT_TEXT_EASE_PATH =
  "M0,0 C0.08,0.25 0.22,0.58 0.42,0.82 C0.62,0.95 0.84,0.995 1,1";

function getViewportGeometries() {
  const viewport = window.visualViewport;
  const width = Math.round(viewport?.width ?? window.innerWidth);
  const height = Math.round(viewport?.height ?? window.innerHeight);
  const panel = calculatePanelGeometry(width, height);
  return {
    panel,
    report: calculateReportGeometry(width, height),
    whitePapers: calculateWhitePaperLayout(width, height, panel),
  };
}

export function InitialIntro({
  whitePapers,
  onMainReady,
  sceneTargets,
}: {
  whitePapers: WhitePaperArticle[];
  onMainReady: () => void;
  sceneTargets: MainSceneRefs;
}) {
  const rootRef = useRef<HTMLElement>(null);
  const sceneRef = useRef<SVGSVGElement>(null);
  const geometryRef = useRef<PanelGeometry>(INITIAL_GEOMETRY);
  const reportGeometryRef = useRef<ReportGeometry>(INITIAL_REPORT_GEOMETRY);
  const whitePaperLayoutRef = useRef<WhitePaperLayoutSet>(
    INITIAL_WHITE_PAPER_LAYOUT,
  );
  const phaseRef = useRef<IntroPhase>("boot");
  const reportMotionRef = useRef({
    greenProgress: 0,
    greenMorphProgress: 0,
    lineDrawProgress: 0,
    lineEraseProgress: 0,
    titleProgress: 0,
    subtitleProgress: 0,
  });
  const whitePaperMotionRef = useRef({ progress: 0, p0ContentProgress: 0 });
  const panelMotionRef = useRef({ progress: 0 });
  const startMainTransitionRef = useRef<(() => void) | null>(null);
  const [geometry, setGeometry] = useState(INITIAL_GEOMETRY);
  const [reportGeometry, setReportGeometry] = useState(INITIAL_REPORT_GEOMETRY);
  const [whitePaperLayout, setWhitePaperLayout] = useState(
    INITIAL_WHITE_PAPER_LAYOUT,
  );
  const [cueDisabled, setCueDisabled] = useState(true);
  const onMainReadyRef = useRef(onMainReady);
  useLayoutEffect(() => { onMainReadyRef.current = onMainReady; }, [onMainReady]);
  const idSeed = useId().replaceAll(":", "");
  const curtainClipId = `intro-curtain-clip-${idSeed}`;
  const shadowFilterId = `intro-panel-shadow-${idSeed}`;
  const paperShadowFilterId = `intro-paper-shadow-${idSeed}`;
  const reportUpperClipId = `intro-report-upper-${idSeed}`;
  const reportLowerClipId = `intro-report-lower-${idSeed}`;

  useGSAP(
    (_context, contextSafe) => {
      const root = rootRef.current;
      const scene = sceneRef.current;
      if (!root || !scene) return;
      const safeContext = contextSafe ?? ((callback: () => void) => callback);

      let cancelled = false;
      const select = gsap.utils.selector(root);
      const logo = select<SVGSVGElement>("[data-intro-logo]")[0];
      const logoPaths = select<SVGPathElement>("[data-logo-path]");
      const panel = select<SVGGElement>("[data-intro-panel]")[0];
      const panelSurface = select<SVGRectElement>("[data-intro-panel-surface]")[0];
      const p0StapleLine = select<SVGLineElement>(
        '[data-white-paper-staple-line="p0"]',
      )[0];
      const p0TopRule = select<SVGRectElement>(
        '[data-white-paper-top-rule="p0"]',
      )[0];
      const curtain = select<SVGRectElement>("[data-intro-curtain]")[0];
      const curtainClip = select<SVGRectElement>("[data-intro-curtain-clip]")[0];
      const greenCanvas = select<SVGRectElement>("[data-report-green]")[0];
      const greenAccents = select<SVGGElement>("[data-report-green-accents]")[0];
      const greenCorners = select<SVGPathElement>("[data-report-green-corner]");
      const introBrand = select<HTMLElement>("[data-intro-brand]")[0];
      const reportLine = select<SVGLineElement>("[data-report-line]")[0];
      const reportTitleScene = select<SVGGElement>("[data-report-title-scene]")[0];
      const reportTitles = select<SVGTextElement>("[data-report-measure]");
      const reportUpperTitle = select<SVGGElement>(
        "[data-report-title-upper]",
      )[0];
      const reportLowerTitle = select<SVGGElement>(
        "[data-report-title-lower]",
      )[0];
      const reportSubtitle = select<SVGTextElement>("[data-report-subtitle]")[0];
      const reportSubtitleLines = select<SVGTSpanElement>(
        "[data-report-subtitle-line]",
      );
      const cueShell = select<HTMLDivElement>("[data-scroll-cue-shell]")[0];
      const reportUpperClip = select<SVGRectElement>("[data-report-upper-clip]")[0];
      const reportLowerClip = select<SVGRectElement>("[data-report-lower-clip]")[0];
      const paperGroups = select<SVGGElement>("[data-white-paper-secondary]");
      const p0Content = select<SVGGElement>(
        '[data-white-paper-content="p0"]',
      )[0];
      const p0ContentPieces = select<SVGElement>(
        '[data-white-paper-content="p0"] > *',
      );
      const prefersReducedMotion = window.matchMedia(
        "(prefers-reduced-motion: reduce)",
      ).matches;
      const reportFluidEase = CustomEase.create(
        "blue-pulse-fluid",
        REPORT_FLUID_EASE_PATH,
      );
      const reportTitleSplitEase = CustomEase.create(
        "blue-pulse-report-title-split",
        REPORT_TITLE_SPLIT_EASE_PATH,
      );
      const curtainExitEase = CustomEase.create(
        "blue-pulse-curtain",
        CURTAIN_EXIT_EASE_PATH,
      );
      const reportTextEase = CustomEase.create(
        "blue-pulse-text",
        REPORT_TEXT_EASE_PATH,
      );
      const curtainProgress = { value: 0 };
      const reportMotion = reportMotionRef.current;
      const whitePaperMotion = whitePaperMotionRef.current;
      const panelMotion = panelMotionRef.current;
      let entryTimeline: gsap.core.Timeline | undefined;
      let exitTimeline: gsap.core.Timeline | undefined;
      let mainTransitionTimeline: gsap.core.Timeline | undefined;
      let resizeFrame: number | undefined;
      let mainTransitionStarted = false;
      let mainGeometry: ReturnType<typeof readMainSceneGeometry> = null;
      const techText = createReportTechText(root, scene);
      let techPrepared = false;
      let techStart: gsap.core.Tween | undefined;

      const updatePhase = (nextPhase: IntroPhase) => {
        phaseRef.current = nextPhase;
        root.dataset.phase = nextPhase;
        setCueDisabled(nextPhase !== "complete");
        if (nextPhase === "complete") {
          techText.settle();
          if (!prefersReducedMotion) techStart = gsap.delayedCall(0.5, () => {
            if (!cancelled && phaseRef.current === "complete") techText.activate();
          });
        }
        if (nextPhase === "main") {
          onMainReadyRef.current();
        }
      };

      const syncCurtain = () => {
        const height = geometryRef.current.viewportHeight * (1 - curtainProgress.value);
        gsap.set([curtain, curtainClip], { attr: { height } });
      };

      const syncReport = () => {
        const nextGeometry = reportGeometryRef.current;
        const greenProgress = Math.max(0, Math.min(reportMotion.greenProgress, 1));
        const greenMorphProgress = Math.max(
          0,
          Math.min(reportMotion.greenMorphProgress, 1),
        );
        const lineDrawProgress = Math.max(0, Math.min(reportMotion.lineDrawProgress, 1));
        const lineEraseProgress = Math.max(0, Math.min(reportMotion.lineEraseProgress, 1));
        const titleProgress = Math.max(0, Math.min(reportMotion.titleProgress, 1));
        const subtitleProgress = Math.max(0, Math.min(reportMotion.subtitleProgress, 1));
        const topDistance = nextGeometry.green.centerY - nextGeometry.green.top;
        const bottomDistance = nextGeometry.green.bottom - nextGeometry.green.centerY;
        const baseGreen = nextGeometry.green;
        const mainGreen = mainGeometry ? {
          x: mainGeometry.green.x, width: mainGeometry.green.width,
          top: mainGeometry.green.y, bottom: mainGeometry.green.y + mainGeometry.green.height,
        } : baseGreen;
        const lerp = (from: number, to: number) =>
          from + (to - from) * greenMorphProgress;
        const greenX = lerp(baseGreen.x, mainGreen.x);
        const greenWidth = lerp(baseGreen.width, mainGreen.width);
        const greenTop =
          greenProgress < 1
            ? nextGeometry.green.centerY - topDistance * greenProgress
            : lerp(baseGreen.top, mainGreen.top);
        const greenBottom =
          greenProgress < 1
            ? nextGeometry.green.centerY + bottomDistance * greenProgress
            : lerp(baseGreen.bottom, mainGreen.bottom);

        gsap.set(greenCanvas, {
          attr: {
            x: greenX,
            y: greenTop,
            width: greenWidth,
            height: Math.max(0, greenBottom - greenTop),
          },
        });
        const cornerPaths = getGreenCornerPaths(
          greenX,
          greenTop,
          greenWidth,
          greenBottom,
          nextGeometry.viewportWidth <= 768,
        );
        greenCorners.forEach((corner, index) => {
          gsap.set(corner, { attr: { d: cornerPaths[index] } });
        });
        gsap.set(greenAccents, { autoAlpha: subtitleProgress });
        gsap.set(introBrand, { autoAlpha: subtitleProgress });
        if (p0TopRule) {
          gsap.set(p0TopRule, {
            autoAlpha:
              Math.min(
                whitePaperMotionRef.current.p0ContentProgress,
                subtitleProgress,
              ) * 0.88,
          });
        }
        const lineDrawEnd = lineDrawProgress * 100;
        const lineEraseStart = lineEraseProgress * 100;
        const lineStart = lineEraseProgress > 0 ? lineEraseStart : 0;
        const lineEnd = lineEraseProgress > 0 ? 100 : lineDrawEnd;
        const seamBleed = INTRO_TIMING.reportClipSeamBleed;

        gsap.set(reportLine, {
          attr: {
            x1: nextGeometry.line.x1,
            x2: nextGeometry.line.x2,
            y1: nextGeometry.line.centerY,
            y2: nextGeometry.line.centerY,
            strokeWidth: nextGeometry.line.strokeWidth,
          },
          drawSVG: `${lineStart}% ${lineEnd}%`,
        });
        gsap.set([reportUpperClip, reportLowerClip], {
          attr: { x: 0, width: nextGeometry.viewportWidth },
        });
        gsap.set(reportUpperClip, {
          attr: {
            y: nextGeometry.title.centerY - nextGeometry.title.halfHeight,
            height: nextGeometry.title.halfHeight + seamBleed,
          },
        });
        gsap.set(reportLowerClip, {
          attr: {
            y: nextGeometry.title.centerY - seamBleed,
            height: nextGeometry.title.halfHeight + seamBleed,
          },
        });
        gsap.set(reportTitles, {
          attr: {
            x: nextGeometry.title.centerX,
            y: nextGeometry.title.centerY,
            fontSize: nextGeometry.title.fontSize,
          },
        });
        const titleOffset =
          nextGeometry.title.fontSize *
          INTRO_TIMING.reportTitleSplitOffset *
          (techText.settled ? 0 : 1 - titleProgress);
        gsap.set(reportUpperTitle, { y: titleOffset });
        gsap.set(reportLowerTitle, { y: -titleOffset });
        gsap.set(reportSubtitle, {
          attr: {
            x: nextGeometry.subtitle.centerX,
            y: nextGeometry.subtitle.y,
            fontSize: nextGeometry.subtitle.fontSize,
          },
          autoAlpha: subtitleProgress,
        });
        reportSubtitleLines.forEach((lineNode, index) => {
          gsap.set(lineNode, {
            attr: {
              x: nextGeometry.subtitle.centerX,
              dy: index === 0 ? 0 : nextGeometry.subtitle.lineHeight,
            },
          });
        });
        gsap.set(reportTitleScene, { autoAlpha: titleProgress });
        if (lineDrawProgress > 0 && lineEraseProgress < 1) {
          gsap.set(reportLine, { autoAlpha: 1 });
        }
      };

      const syncPanel = () => {
        const current = geometryRef.current;
        const target = mainGeometry?.paper ?? current;
        const progress = Math.max(0, Math.min(panelMotion.progress, 1));
        const lerp = (from: number, to: number) =>
          from + (to - from) * progress;
        const p0 = whitePaperLayoutRef.current.papers.find(
          (paper) => paper.id === "p0",
        );

        gsap.set(panelSurface, {
          attr: {
            x: lerp(current.x, target.x),
            y: lerp(current.y, target.y),
            width: lerp(current.width, target.width),
            height: lerp(current.height, target.height),
          },
        });

        if (p0) {
          const source = getWhitePaperStapleGeometry(p0.width);
          const targetLine = {
            x1: target.x - p0.x + source.x1,
            y1: target.y - p0.y + source.y1,
            x2: target.x - p0.x + source.x2,
            y2: target.y - p0.y + source.y2,
          };
          gsap.set(p0StapleLine, {
            attr: {
              x1: lerp(source.x1, targetLine.x1),
              y1: lerp(source.y1, targetLine.y1),
              x2: lerp(source.x2, targetLine.x2),
              y2: lerp(source.y2, targetLine.y2),
            },
          });
          if (p0TopRule) {
            gsap.set(p0TopRule, {
              attr: {
                x: lerp(current.x, target.x) - p0.x,
                y: lerp(current.y, target.y) - p0.y,
                width: lerp(current.width, target.width),
              },
            });
          }
        }
      };

      const syncWhitePapers = (nextLayout = whitePaperLayoutRef.current) => {
        const { progress, p0ContentProgress } = whitePaperMotionRef.current;
        const papersById = new Map(
          nextLayout.papers.map((paper) => [paper.id, paper]),
        );

        paperGroups.forEach((target) => {
          const paper = papersById.get(
            target.dataset.whitePaperSecondary as WhitePaperId,
          );
          if (!paper) return;
          gsap.set(target, {
            x: paper.entryX * (1 - progress),
            autoAlpha: progress,
          });
        });

        const p0 = papersById.get("p0");
        if (p0Content && p0) {
          gsap.set(p0Content, {
            x: p0.contentEntryX * (1 - p0ContentProgress),
            autoAlpha: p0ContentProgress,
          });
        }
        if (p0TopRule) {
          gsap.set(p0TopRule, {
            autoAlpha:
              Math.min(
                p0ContentProgress,
                reportMotionRef.current.subtitleProgress,
              ) * 0.88,
          });
        }
      };

      const runExit = () => {
        if (["exiting", "reporting", "complete"].includes(phaseRef.current)) return;

        updatePhase("exiting");

        if (prefersReducedMotion) {
          gsap.set(logo, { autoAlpha: 0 });
          gsap.set(cueShell, { autoAlpha: 1 });
          gsap.set(panel, { autoAlpha: 1, scale: 1 });
          curtainProgress.value = 1;
          reportMotion.greenProgress = 1;
          reportMotion.greenMorphProgress = 0;
          reportMotion.lineDrawProgress = 0;
          reportMotion.lineEraseProgress = 0;
          reportMotion.titleProgress = 1;
          reportMotion.subtitleProgress = 1;
          whitePaperMotionRef.current.progress = 1;
          whitePaperMotionRef.current.p0ContentProgress = 1;
          syncCurtain();
          syncReport();
          panelMotion.progress = 0;
          syncPanel();
          syncWhitePapers();
          gsap.set(p0ContentPieces, { autoAlpha: 1 });
          gsap.set(reportLine, { drawSVG: "0 0", autoAlpha: 0 });
          updatePhase("complete");
          return;
        }

        exitTimeline = gsap
          .timeline({
            defaults: { overwrite: "auto" },
            onComplete: () => updatePhase("complete"),
          })
          .addLabel("exitStart", 0)
          .to(
            curtainProgress,
            {
              value: 1,
              duration: INTRO_TIMING.curtainExit,
              ease: curtainExitEase,
              onUpdate: syncCurtain,
            },
            "exitStart",
          )
          .addLabel(
            "greenStart",
            `exitStart+=${INTRO_TIMING.reportGreenDelay}`,
          )
          .call(() => updatePhase("reporting"), [], "greenStart")
          .to(
            reportMotion,
            {
              greenProgress: 1,
              duration: INTRO_TIMING.reportGreenExpand,
              ease: reportFluidEase,
              onUpdate: syncReport,
            },
            "greenStart",
          )
          .addLabel(
            "greenEnd",
            `greenStart+=${INTRO_TIMING.reportGreenExpand}`,
          )
          .addLabel(
            "lineStart",
            `greenEnd+=${INTRO_TIMING.reportGreenHold}`,
          )
          .to({}, { duration: INTRO_TIMING.reportGreenHold }, "greenEnd")
          .set(reportLine, { autoAlpha: 1 }, "lineStart")
          .to(
            whitePaperMotion,
            {
              progress: 1,
              duration: INTRO_TIMING.whitePaperEntry,
              ease: "power3.out",
              onUpdate: () => syncWhitePapers(),
            },
            "lineStart",
          )
          .to(
            reportMotion,
            {
              lineDrawProgress: 1,
              duration: INTRO_TIMING.reportLineDraw,
              ease: reportFluidEase,
              onUpdate: syncReport,
            },
            "lineStart",
          )
          .addLabel(
            "lineComplete",
            `lineStart+=${INTRO_TIMING.reportLineDraw}`,
          )
          .addLabel(
            "titleStart",
            "lineComplete",
          )
          .to(
            reportMotion,
            {
              titleProgress: 1,
              duration: INTRO_TIMING.reportTitleReveal,
              ease: reportTitleSplitEase,
              onUpdate: syncReport,
            },
            "titleStart",
          )
          .addLabel(
            "titleComplete",
            `titleStart+=${INTRO_TIMING.reportTitleReveal}`,
          )
          .to(
            reportMotion,
            {
              subtitleProgress: 1,
              duration: INTRO_TIMING.reportSubtitleFade,
              ease: reportTextEase,
              onUpdate: syncReport,
            },
            `titleComplete+=${INTRO_TIMING.reportSubtitleDelay}`,
          )
          .addLabel(
            "subtitleComplete",
            `titleComplete+=${INTRO_TIMING.reportSubtitleDelay + INTRO_TIMING.reportSubtitleFade}`,
          )
          .to(
            cueShell,
            {
              autoAlpha: 1,
              duration: INTRO_TIMING.reportCueFade,
              ease: "power2.out",
            },
            "subtitleComplete",
          )
          .addLabel(
            "eraseStart",
            `titleComplete+=${INTRO_TIMING.reportTitleHold}`,
          )
          .to(
            reportMotion,
            {
              lineEraseProgress: 1,
              duration: INTRO_TIMING.reportLineErase,
              ease: reportFluidEase,
              onUpdate: syncReport,
              onComplete: () => {
                reportMotion.lineDrawProgress = 0;
                reportMotion.lineEraseProgress = 0;
                syncReport();
                gsap.set(reportLine, { autoAlpha: 0, drawSVG: "0 0" });
              },
            },
            "eraseStart",
          );
        exitTimeline
          .to(
            whitePaperMotion,
            {
              p0ContentProgress: 1,
              duration: INTRO_TIMING.p0ContentReveal,
              ease: "power3.out",
              onUpdate: () => syncWhitePapers(),
            },
            "eraseStart",
          )
          .to(
            p0ContentPieces,
            {
              autoAlpha: 1,
              duration: 0.12,
              ease: "power2.out",
              stagger: 0.026,
            },
            "eraseStart+=0.05",
        );
      };

      const startMainTransition = () => {
        if (mainTransitionStarted || phaseRef.current !== "complete") return;
        mainTransitionStarted = true;
        techStart?.kill();
        techText.beginExit();
        updatePhase("transitioning");

        if (prefersReducedMotion) {
          reportMotion.titleProgress = 0;
          reportMotion.subtitleProgress = 0;
          reportMotion.greenMorphProgress = 1;
          whitePaperMotion.progress = 0;
          whitePaperMotion.p0ContentProgress = 0;
          panelMotion.progress = 1;
          syncReport();
          syncWhitePapers();
          syncPanel();
          gsap.set(cueShell, { autoAlpha: 0 });
          techText.dispose();
          updatePhase("main");
          return;
        }

        mainTransitionTimeline = gsap
          .timeline({
            defaults: { overwrite: "auto" },
            onComplete: () => updatePhase("main"),
          })
          .to(
            reportMotion,
            {
              titleProgress: 0,
              subtitleProgress: 0,
              duration: INTRO_TIMING.mainTitleFade,
              ease: "power2.in",
              onUpdate: syncReport,
            },
            0,
          )
          .call(() => techText.dispose(), [], INTRO_TIMING.mainTitleFade)
          .to(
            cueShell,
            {
              autoAlpha: 0,
              duration: INTRO_TIMING.reportCueFade,
              ease: "power2.in",
            },
            INTRO_TIMING.mainButtonSettle,
          )
          .to(
            whitePaperMotion,
            {
              progress: 0,
              duration: INTRO_TIMING.mainPaperExit,
              ease: "power3.in",
              onUpdate: syncWhitePapers,
            },
            0.06,
          )
          .to(
            reportMotion,
            {
              greenMorphProgress: 1,
              duration: INTRO_TIMING.mainGreenMorph,
              ease: reportFluidEase,
              onUpdate: syncReport,
            },
            INTRO_TIMING.mainGreenDelay,
          )
          .to(
            whitePaperMotion,
            {
              p0ContentProgress: 0,
              duration: INTRO_TIMING.mainP0ContentExit,
              ease: "power3.in",
              onUpdate: syncWhitePapers,
            },
            INTRO_TIMING.mainP0Delay,
          )
          .to(
            panelMotion,
            {
              progress: 1,
              duration: INTRO_TIMING.mainP0Morph,
              ease: reportFluidEase,
              onUpdate: syncPanel,
            },
            INTRO_TIMING.mainP0Delay,
          );
      };

      const startExit = safeContext(runExit);
      startMainTransitionRef.current = safeContext(startMainTransition);

      const onResize = () => {
        const nextGeometries = getViewportGeometries();
        geometryRef.current = nextGeometries.panel;
        reportGeometryRef.current = nextGeometries.report;
        whitePaperLayoutRef.current = nextGeometries.whitePapers;
        // Update the SVG coordinate space before measuring CSS endpoints. React
        // commits the same viewBox below; no layout reads occur in tween updates.
        scene.setAttribute("viewBox", `0 0 ${nextGeometries.panel.viewportWidth} ${nextGeometries.panel.viewportHeight}`);
        mainGeometry = readMainSceneGeometry(scene, sceneTargets);
        setGeometry(nextGeometries.panel);
        setReportGeometry(nextGeometries.report);
        setWhitePaperLayout(nextGeometries.whitePapers);
        syncCurtain();
        syncReport();
        syncWhitePapers(nextGeometries.whitePapers);
        syncPanel();

        if (resizeFrame !== undefined) cancelAnimationFrame(resizeFrame);
        resizeFrame = requestAnimationFrame(() => {
          resizeFrame = undefined;
          safeContext(() => {
            mainGeometry = readMainSceneGeometry(scene, sceneTargets);
            syncCurtain();
            syncReport();
            syncWhitePapers(nextGeometries.whitePapers);
            syncPanel();
            if (techPrepared) techText.prepare(nextGeometries.report);
          })();
        });
      };

      window.addEventListener("resize", onResize, { passive: true });
      window.visualViewport?.addEventListener("resize", onResize, { passive: true });
      onResize();

      gsap.set(logoPaths, { drawSVG: "0 0" });
      gsap.set(reportTitleScene, { autoAlpha: 0 });
      gsap.set(reportLine, { autoAlpha: 0, drawSVG: "0 0" });
      gsap.set(reportSubtitle, { autoAlpha: 0 });
      gsap.set(greenAccents, { autoAlpha: 0 });
      gsap.set(introBrand, { autoAlpha: 0 });
      gsap.set(cueShell, { autoAlpha: 0 });
      gsap.set(p0ContentPieces, { autoAlpha: 0 });
      if (p0TopRule) gsap.set(p0TopRule, { autoAlpha: 0 });
      syncCurtain();
      syncReport();
      syncWhitePapers();
      syncPanel();

      const playEntry = safeContext(() => {
        if (cancelled) return;
        techText.prepare(reportGeometryRef.current);
        techPrepared = true;
        if (prefersReducedMotion) {
          runExit();
          return;
        }

        const panelGeometry = geometryRef.current;
        const panelCenterX = panelGeometry.x + panelGeometry.width / 2;
        const panelCenterY = panelGeometry.y + panelGeometry.height / 2;
        gsap.set(panel, { svgOrigin: `${panelCenterX} ${panelCenterY}` });

        entryTimeline = gsap.timeline({ defaults: { overwrite: "auto" } });
        entryTimeline
          .call(() => updatePhase("logo"), [], INTRO_SEQUENCE.logoStart)
          .to(logoPaths, {
            drawSVG: "0 100%",
            duration: INTRO_TIMING.logoDraw,
            ease: "power1.inOut",
          }, INTRO_SEQUENCE.logoStart)
          .to({}, { duration: INTRO_TIMING.logoHold })
          .to(logo, {
            autoAlpha: 0,
            duration: INTRO_TIMING.logoFade,
            ease: "power1.out",
          })
          .fromTo(
            panel,
            {
              autoAlpha: 0,
              scale: INTRO_TIMING.panelInitialScale,
            },
            {
              autoAlpha: 1,
              scale: 1,
              duration: INTRO_TIMING.panelRevealDuration,
              ease: INTRO_TIMING.panelRevealEase,
            },
            INTRO_SEQUENCE.panelStart,
          )
          .call(startExit, [], INTRO_SEQUENCE.curtainStart);
      });

      void (document.fonts?.ready ?? Promise.resolve()).then(() => playEntry());

      return () => {
        cancelled = true;
        entryTimeline?.kill();
        exitTimeline?.kill();
        mainTransitionTimeline?.kill();
        techStart?.kill();
        techText.dispose();
        startMainTransitionRef.current = null;
        window.removeEventListener("resize", onResize);
        window.visualViewport?.removeEventListener("resize", onResize);
        if (resizeFrame !== undefined) cancelAnimationFrame(resizeFrame);
      };
    },
    { scope: rootRef },
  );

  const paperLayoutsById = new Map(
    whitePaperLayout.papers.map((paper) => [paper.id, paper]),
  );
  const articlesById = new Map(
    whitePapers.map((article) => [article.id, article]),
  );
  const cueGeometry = calculateCueGeometry(reportGeometry);
  const brandGeometry = calculateBrandGeometry(reportGeometry, geometry);

  return (
    <main
      ref={rootRef}
      className={styles.stage}
      data-phase="boot"
      aria-label={INTRO_COPY.ariaLabel}
    >
      <h1 className={styles.srOnly}>{INTRO_COPY.srHeading}</h1>
      <svg
        ref={sceneRef}
        className={styles.scene}
        viewBox={`0 0 ${geometry.viewportWidth} ${geometry.viewportHeight}`}
        preserveAspectRatio="none"
        aria-hidden="true"
      >
        <defs>
          <clipPath id={curtainClipId} clipPathUnits="userSpaceOnUse">
            <rect
              data-intro-curtain-clip
              x="0"
              y="0"
              width={geometry.viewportWidth}
              height={geometry.viewportHeight}
            />
          </clipPath>
          <clipPath id={reportUpperClipId} clipPathUnits="userSpaceOnUse">
            <rect
              data-report-upper-clip
              x="0"
              y={reportGeometry.title.centerY}
              width={reportGeometry.viewportWidth}
              height="0"
            />
          </clipPath>
          <clipPath id={reportLowerClipId} clipPathUnits="userSpaceOnUse">
            <rect
              data-report-lower-clip
              x="0"
              y={reportGeometry.title.centerY}
              width={reportGeometry.viewportWidth}
              height="0"
            />
          </clipPath>
          <filter
            id={shadowFilterId}
            x="-35%"
            y="-35%"
            width="175%"
            height="185%"
            colorInterpolationFilters="sRGB"
          >
            <feDropShadow
              dx="0"
              dy="22"
              stdDeviation="26"
              floodColor="#121110"
              floodOpacity="0.32"
            />
          </filter>
          <filter
            id={paperShadowFilterId}
            x="-25%"
            y="-25%"
            width="160%"
            height="170%"
            colorInterpolationFilters="sRGB"
          >
            <feDropShadow
              dx="0"
              dy="8"
              stdDeviation="10"
              floodColor="#121110"
              floodOpacity="0.18"
            />
          </filter>
        </defs>

        <rect
          x="0"
          y="0"
          width={geometry.viewportWidth}
          height={geometry.viewportHeight}
          fill={INTRO_COLORS.page}
        />
        <rect
          data-intro-curtain
          x="0"
          y="0"
          width={geometry.viewportWidth}
          height={geometry.viewportHeight}
          fill={INTRO_COLORS.curtain}
        />
        <GreenCanvas
          geometry={reportGeometry}
          fill={INTRO_COLORS.reportGreen}
          accentColor={INTRO_COLORS.reportAccent}
        />
        <FloatingCanvas
          geometry={geometry}
          curtainClipId={curtainClipId}
          shadowFilterId={shadowFilterId}
          lightFill={INTRO_COLORS.panel}
          darkFill={INTRO_COLORS.curtain}
        >
          <WhitePaper
            article={articlesById.get("p0")!}
            layout={paperLayoutsById.get("p0")!}
            surfaceWidth={geometry.width}
            animated={false}
            renderSurface={false}
          />
        </FloatingCanvas>
        {(["p2", "p1", "p3", "p4", "p5"] as const).map((id) => (
          <WhitePaper
            key={id}
            article={articlesById.get(id)!}
            layout={paperLayoutsById.get(id)!}
            shadowFilterId={paperShadowFilterId}
          />
        ))}
        <LatestReportTitle
          geometry={reportGeometry}
          upperClipId={reportUpperClipId}
          lowerClipId={reportLowerClipId}
          titleColor={INTRO_COLORS.reportLine}
          subtitleColor={INTRO_COLORS.reportSubtitle}
          titleId={`intro-report-text-${idSeed}`}
        />
        <ReportLine geometry={reportGeometry} color={INTRO_COLORS.reportLine} />
      </svg>

      <IntroBrandBar geometry={brandGeometry} />

      <LogoMark />

      <div
        className={styles.cueShell}
        data-scroll-cue-shell
        style={{ left: cueGeometry.centerX, top: cueGeometry.centerY }}
      >
        <ScrollCueButton
          disabled={cueDisabled}
          onClick={() => startMainTransitionRef.current?.()}
        />
      </div>

    </main>
  );
}
