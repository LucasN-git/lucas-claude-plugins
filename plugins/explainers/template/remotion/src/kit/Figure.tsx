import React from 'react';
import {C, M, STROKE} from './theme';
import {clamp01, mix, monotone, type Pt} from './anim';
import {DrawPath} from './Draw';
import {borderFill} from './Creation';

// The people of these videos: a jointed figure with a translucent torso and head, bright outline,
// line limbs with round hands and short feet. No face; what a person feels or does shows in the
// posture (lean, head tilt, arms) and the role in one accessory. Poses blend smoothly into each
// other (`blendPose`), so a figure never jumps from one posture to the next.
//
// Coordinates: origin = between the feet on the ground, y down, the figure faces +x (`face` = 1) or
// -x (-1). At scale 1 a standing figure is 192 px tall.

export type Limb = [number, number]; // [angle at the root, bend at the middle joint], degrees
export type Pose = {
  lean: number; // torso tilt, + = toward the face direction
  head: number; // head tilt relative to the torso, + = nod forward / down
  armF: Limb; // front arm: shoulder angle from hanging (+ = raise forward), elbow bend (+ = forearm forward/up)
  armB: Limb; // back arm, same convention, drawn behind the torso
  legF: Limb; // front leg: hip angle from vertical (+ = forward), knee bend (- = shin back)
  legB: Limb;
};

const L = {torso: 62, neck: 12, headR: 21, upper: 33, fore: 31, thigh: 38, shin: 38, foot: 13, hand: 6};
const HIP_H = L.thigh + L.shin; // hip height when standing straight

export const POSES = {
  stand: {lean: 0, head: 0, armF: [10, 12], armB: [-8, 10], legF: [5, 0], legB: [-5, 0]},
  attention: {lean: -2, head: -4, armF: [4, 6], armB: [-4, 6], legF: [3, 0], legB: [-3, 0]},
  give: {lean: 7, head: 6, armF: [72, 14], armB: [-10, 12], legF: [10, 0], legB: [-8, 0]},
  receive: {lean: 3, head: 4, armF: [58, 30], armB: [-6, 10], legF: [6, 0], legB: [-6, 0]},
  point: {lean: 2, head: -6, armF: [112, 4], armB: [-10, 12], legF: [6, 0], legB: [-6, 0]},
  pointDown: {lean: 10, head: 18, armF: [62, 4], armB: [-12, 14], legF: [6, 0], legB: [-6, 0]},
  write: {lean: 16, head: 22, armF: [42, 74], armB: [24, 64], legF: [6, 0], legB: [-6, 0]},
  hold: {lean: 2, head: 8, armF: [30, 86], armB: [22, 86], legF: [5, 0], legB: [-5, 0]},
  think: {lean: -2, head: 10, armF: [24, 136], armB: [18, 70], legF: [5, 0], legB: [-5, 0]},
  speak: {lean: 3, head: -6, armF: [48, 56], armB: [-8, 12], legF: [6, 0], legB: [-6, 0]},
  wave: {lean: 0, head: -4, armF: [150, 30], armB: [-8, 12], legF: [5, 0], legB: [-5, 0]},
  sit: {lean: 4, head: 6, armF: [36, 50], armB: [26, 44], legF: [88, -86], legB: [84, -80]},
  sleep: {lean: 0, head: -12, armF: [16, 28], armB: [6, 34], legF: [22, -30], legB: [14, -18]},
  slump: {lean: 14, head: 26, armF: [4, 4], armB: [-2, 4], legF: [4, 0], legB: [-4, 0]},
} satisfies Record<string, Pose>;

export type PoseName = keyof typeof POSES;

const mixLimb = (a: Limb, b: Limb, t: number): Limb => [mix(a[0], b[0], t), mix(a[1], b[1], t)];

/** Blend two poses (0 = a, 1 = b). Feed it `play(...)` so the change is manim-smooth. */
export function blendPose(a: Pose, b: Pose, t: number): Pose {
  return {
    lean: mix(a.lean, b.lean, t),
    head: mix(a.head, b.head, t),
    armF: mixLimb(a.armF, b.armF, t),
    armB: mixLimb(a.armB, b.armB, t),
    legF: mixLimb(a.legF, b.legF, t),
    legB: mixLimb(a.legB, b.legB, t),
  };
}

/** Pose through a list of [frame, pose] keys, blended with smooth between keys. */
export function poseAt(frame: number, keyList: Array<[number, Pose]>): Pose {
  const k = monotone(keyList);
  if (frame <= k[0][0]) return k[0][1];
  for (let i = 1; i < k.length; i++) {
    if (frame <= k[i][0]) {
      const t = clamp01((frame - k[i - 1][0]) / Math.max(1, k[i][0] - k[i - 1][0]));
      return blendPose(k[i - 1][1], k[i][1], t * t * t * (10 - 15 * t + 6 * t * t));
    }
  }
  return k[k.length - 1][1];
}

/** A walking stride at `phase` (one unit = one step, take it from walkPath().phase); `amount` 0..1 fades it in. */
export function walkPose(phase: number, amount = 1, base: Pose = POSES.stand): Pose {
  const s = Math.sin(phase * Math.PI);
  const c = Math.cos(phase * Math.PI);
  const w: Pose = {
    lean: 5,
    head: 2,
    armF: [-22 * s, 18 + 6 * c],
    armB: [22 * s, 18 - 6 * c],
    legF: [24 * s, -Math.max(0, 34 * c)],
    legB: [-24 * s, -Math.max(0, -34 * c)],
  };
  return blendPose(base, w, clamp01(amount));
}

const dirDown = (deg: number) => ({x: Math.sin((deg * Math.PI) / 180), y: Math.cos((deg * Math.PI) / 180)});
const add = (p: Pt, v: Pt, l: number): Pt => ({x: p.x + v.x * l, y: p.y + v.y * l});

export type Joints = {
  hip: Pt;
  neck: Pt;
  shoulder: Pt;
  chest: Pt;
  head: Pt;
  elbowF: Pt;
  handF: Pt;
  elbowB: Pt;
  handB: Pt;
  kneeF: Pt;
  footF: Pt;
  toeF: Pt;
  kneeB: Pt;
  footB: Pt;
  toeB: Pt;
};

/** Joint positions in figure coordinates (face = +x, before mirroring and scaling). */
function joints(p: Pose, grounded: boolean): Joints {
  let hip = {x: 0, y: -HIP_H};
  const legPts = (leg: Limb) => {
    const knee = add(hip, dirDown(leg[0]), L.thigh);
    const foot = add(knee, dirDown(leg[0] + leg[1]), L.shin);
    return {knee, foot};
  };
  if (grounded) {
    const lf = legPts(p.legF);
    const lb = legPts(p.legB);
    const lowest = Math.max(lf.foot.y, lb.foot.y);
    hip = {x: 0, y: hip.y - lowest};
  }
  const f = legPts(p.legF);
  const b = legPts(p.legB);
  const up = dirDown(180 - p.lean); // torso direction (up, tilted forward by lean)
  const neck = add(hip, up, L.torso);
  const shoulder = add(hip, up, L.torso - 7);
  const head = add(neck, dirDown(180 - p.lean - p.head), L.neck + L.headR);
  const arm = (a: Limb) => {
    const elbow = add(shoulder, dirDown(p.lean + a[0]), L.upper);
    const hand = add(elbow, dirDown(p.lean + a[0] + a[1]), L.fore);
    return {elbow, hand};
  };
  const af = arm(p.armF);
  const ab = arm(p.armB);
  const toe = (foot: Pt) => ({x: foot.x + L.foot, y: foot.y});
  return {
    hip,
    neck,
    shoulder,
    chest: add(hip, up, L.torso * 0.62),
    head,
    elbowF: af.elbow,
    handF: af.hand,
    elbowB: ab.elbow,
    handB: ab.hand,
    kneeF: f.knee,
    footF: f.foot,
    toeF: toe(f.foot),
    kneeB: b.knee,
    footB: b.foot,
    toeB: toe(b.foot),
  };
}

export type FigureOpts = {x: number; y: number; scale?: number; face?: 1 | -1; pose?: Pose; rotate?: number; grounded?: boolean};

/**
 * World positions of a figure's joints (hands for handing things over, chest/shoulder for threads,
 * head for a speech bubble). Same options as <Figure>; `rotate` (deg) turns the figure about its hip.
 */
export function figureJoints({x, y, scale = 1, face = 1, pose = POSES.stand, rotate = 0, grounded = true}: FigureOpts): Joints {
  const j = joints(pose, grounded);
  const a = (rotate * Math.PI) / 180;
  const hip = j.hip;
  const tr = (p: Pt): Pt => {
    // rotate about the hip in figure space, mirror, scale, place
    const dx = p.x - hip.x;
    const dy = p.y - hip.y;
    const rx = hip.x + dx * Math.cos(a) - dy * Math.sin(a);
    const ry = hip.y + dx * Math.sin(a) + dy * Math.cos(a);
    return {x: x + rx * face * scale, y: y + ry * scale};
  };
  const out = {} as Joints;
  (Object.keys(j) as Array<keyof Joints>).forEach((k) => (out[k] = tr(j[k])));
  return out;
}

export type Accessory = 'none' | 'cap' | 'compass' | 'wrench' | 'laptop' | 'pencil' | 'list' | 'headset';

// Body tints: low-saturation, never a meaning colour.
const TONES = ['#9DB4CC', '#CDB79E', '#B6A8CF', '#A8C4B4'];

/** Accessory drawn at its anchor, in figure coordinates (already facing +x). */
const AccessoryShape: React.FC<{kind: Accessory; j: Joints; pose: Pose; color?: string}> = ({kind, j, pose, color}) => {
  const ink = color ?? C.ink2;
  const sw = STROKE.thin;
  switch (kind) {
    case 'cap': {
      // peaked officer's cap on the head, tilting with it
      const tilt = pose.lean + pose.head;
      return (
        <g transform={`translate(${j.head.x} ${j.head.y}) rotate(${tilt})`}>
          <path d="M -20 -10 Q -21 -30 0 -31 Q 21 -30 20 -10 Z" fill={ink} fillOpacity={0.25} stroke={ink} strokeWidth={sw} strokeLinejoin="round" />
          <line x1={-21} y1={-11} x2={21} y2={-11} stroke={ink} strokeWidth={sw + 1} strokeLinecap="round" />
          <path d="M 8 -10 Q 26 -10 32 -4" fill="none" stroke={ink} strokeWidth={sw + 1} strokeLinecap="round" />
        </g>
      );
    }
    case 'headset': {
      const tilt = pose.lean + pose.head;
      return (
        <g transform={`translate(${j.head.x} ${j.head.y}) rotate(${tilt})`} fill="none" stroke={ink} strokeWidth={sw} strokeLinecap="round">
          <path d="M -17 -2 Q -18 -26 0 -27 Q 18 -26 17 -2" />
          <path d="M 17 2 Q 16 16 4 18" />
        </g>
      );
    }
    case 'compass':
      return (
        <g transform={`translate(${j.handB.x} ${j.handB.y + 4})`}>
          <circle r={14} fill={ink} fillOpacity={0.2} stroke={ink} strokeWidth={sw} />
          <path d="M 0 -9 L 3.5 0 L 0 9 L -3.5 0 Z" fill={ink} />
        </g>
      );
    case 'wrench':
      return (
        <g transform={`translate(${j.handB.x} ${j.handB.y}) rotate(${pose.lean + pose.armB[0] + pose.armB[1] + 8})`} fill="none" stroke={ink} strokeWidth={sw} strokeLinecap="round" strokeLinejoin="round">
          <line x1={0} y1={-4} x2={0} y2={30} strokeWidth={sw + 2} />
          <path d="M -9 30 Q -11 44 0 46 Q 11 44 9 30 M -5 46 L -5 38 M 5 46 L 5 38" />
        </g>
      );
    case 'pencil':
      return (
        <g transform={`translate(${j.handF.x} ${j.handF.y}) rotate(${pose.lean + pose.armF[0] + pose.armF[1] - 20})`} stroke={ink} strokeWidth={sw} strokeLinejoin="round" strokeLinecap="round">
          <path d="M -3 -24 L 3 -24 L 3 6 L 0 14 L -3 6 Z" fill={ink} fillOpacity={0.25} />
        </g>
      );
    case 'list':
      return (
        <g transform={`translate(${j.handB.x + 6} ${j.handB.y - 6}) rotate(-6)`} stroke={color ?? C.paper} strokeLinecap="round">
          <rect x={-14} y={-20} width={28} height={36} rx={3} fill={color ?? C.paper} fillOpacity={0.18} strokeWidth={sw - 0.5} />
          {[-10, -2, 6].map((ly) => (
            <line key={ly} x1={-8} y1={ly} x2={8} y2={ly} strokeWidth={2} />
          ))}
        </g>
      );
    case 'laptop': {
      // open laptop held in front at both hands
      const cx = (j.handF.x + j.handB.x) / 2 + 6;
      const cy = (j.handF.y + j.handB.y) / 2;
      return (
        <g transform={`translate(${cx} ${cy})`} stroke={ink} strokeWidth={sw} strokeLinejoin="round">
          <path d="M -26 0 L 26 0 L 30 6 L -22 6 Z" fill={ink} fillOpacity={0.25} />
          <path d="M -22 0 L -12 -34 L 32 -34 L 22 0 Z" fill={M.GREY_D} fillOpacity={0.6} />
        </g>
      );
    }
    default:
      return null;
  }
};

/**
 * A person. `pose` from POSES / blendPose / walkPose. `accessory` shows the role; `morphTo` with
 * `morphT` turns it into another accessory (FadeTransform). `draw` (0 → 1, use doubleSmooth) brings
 * the figure in as manim's DrawBorderThenFill. `rotate` turns the whole body about the hip (−90 =
 * lying on the back, head toward −x when facing +x). `holding` is any item drawn at the front hand.
 */
export const Figure: React.FC<
  FigureOpts & {
    accessory?: Accessory;
    morphTo?: Accessory;
    morphT?: number;
    tone?: number;
    opacity?: number;
    draw?: number;
    dim?: number;
    ghost?: boolean;
    /** outline colour of a ghost figure (default C.mute), e.g. a red dashed "missing person" */
    ghostColor?: string;
    /** a ghost figure keeps its accessory (a dashed, hypothetical person who is still recognisable by role) */
    ghostAccessory?: boolean;
    holding?: React.ReactNode;
    /**
     * Detaches the accessory from the figure (the cap lifting off the captain, S17): offset in figure
     * units (x toward the way the figure faces, up is −y), rotation in degrees about the accessory's
     * anchor, and an opacity factor. Omit it and the accessory sits where the pose puts it.
     */
    lift?: {x?: number; y?: number; rotate?: number; opacity?: number};
    /** optional colour of the accessory (default: C.ink2, the list C.paper), e.g. when C.paper means quotes */
    accessoryColor?: string;
    /** optional outline colour of a (non-ghost) figure (default C.ink2), e.g. a figure lit in a topic colour */
    stroke?: string;
    /** optional body tint (default: the tone's tint), e.g. the colour of a lit figure */
    tint?: string;
  }
> = ({x, y, scale = 1, face = 1, pose = POSES.stand, rotate = 0, grounded = true, accessory = 'none', morphTo, morphT = 0, tone = 0, opacity = 1, draw = 1, dim = 0, ghost = false, ghostColor, ghostAccessory = false, holding, lift, accessoryColor, stroke, tint: tintProp}) => {
  if (opacity <= 0.001 || draw <= 0.001) return null;
  const j = joints(pose, grounded);
  const {draw: line, fill} = borderFill(draw);
  const tint = tintProp ?? TONES[tone % TONES.length];
  const outline = ghost ? (ghostColor ?? C.mute) : (stroke ?? C.ink2);
  const limbW = 7;
  const sw = mix(STROKE.border, STROKE.thin, fill);
  const fillOp = ghost ? 0 : 0.3 * fill;
  const up = dirDown(180 - pose.lean);
  const side = {x: -up.y, y: up.x}; // perpendicular to the torso
  const hem = add(j.hip, up, -12); // the coat ends a little below the hip
  const torsoPts = [add(hem, side, 18), add(j.shoulder, side, 19), add(j.shoulder, side, -18), add(hem, side, -17)];
  const torso = `M${torsoPts[0].x} ${torsoPts[0].y} L${torsoPts[1].x} ${torsoPts[1].y} Q${j.neck.x + up.x * 12} ${j.neck.y + up.y * 12} ${torsoPts[2].x} ${torsoPts[2].y} L${torsoPts[3].x} ${torsoPts[3].y} Q${hem.x - up.x * 5} ${hem.y - up.y * 5} ${torsoPts[0].x} ${torsoPts[0].y} Z`;
  const limb = (a: Pt, b: Pt, c: Pt) => `M${a.x} ${a.y} L${b.x} ${b.y} L${c.x} ${c.y}`;
  const legF = `${limb(j.hip, j.kneeF, j.footF)} L${j.toeF.x} ${j.toeF.y}`;
  const legB = `${limb(j.hip, j.kneeB, j.footB)} L${j.toeB.x} ${j.toeB.y}`;
  const armF = limb(j.shoulder, j.elbowF, j.handF);
  const armB = limb(j.shoulder, j.elbowB, j.handB);
  const head = `M${j.head.x} ${j.head.y - L.headR} A${L.headR} ${L.headR} 0 1 1 ${j.head.x - 0.01} ${j.head.y - L.headR} Z`;
  const back = 0.6; // limbs behind the torso are dimmer
  const a = clamp01(1 - morphT) * (lift?.opacity ?? 1);
  const b = clamp01(morphT);
  // where the accessory hangs (its anchor), so a lifted accessory turns about itself
  const anchor = accessory === 'cap' || accessory === 'headset' ? j.head : accessory === 'pencil' ? j.handF : j.handB;
  const liftT = lift ? `translate(${lift.x ?? 0} ${lift.y ?? 0}) rotate(${lift.rotate ?? 0} ${anchor.x} ${anchor.y})` : undefined;
  return (
    <g
      transform={`translate(${x} ${y}) scale(${face * scale} ${scale}) rotate(${rotate} ${j.hip.x} ${j.hip.y})`}
      opacity={opacity * (1 - dim * 0.65)}
      fill="none"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <g opacity={back}>
        <DrawPath d={armB} progress={line} stroke={outline} width={limbW} />
        <DrawPath d={legB} progress={line} stroke={outline} width={limbW} />
        {fill > 0 ? <circle cx={j.handB.x} cy={j.handB.y} r={L.hand * fill} fill={outline} /> : null}
      </g>
      {(!ghost || ghostAccessory) && accessory !== 'cap' && accessory !== 'headset' && a > 0.01 && fill > 0.5 ? (
        <g opacity={a * (fill - 0.5) * 2} transform={liftT}>
          <AccessoryShape kind={accessory} j={j} pose={pose} color={accessoryColor} />
        </g>
      ) : null}
      <path d={torso} fill={tint} fillOpacity={fillOp} stroke="none" />
      <DrawPath d={torso} progress={line} stroke={outline} width={sw} dash={ghost ? '7 7' : undefined} />
      <DrawPath d={legF} progress={line} stroke={outline} width={limbW} />
      <path d={head} fill={tint} fillOpacity={fillOp} stroke="none" />
      <DrawPath d={head} progress={line} stroke={outline} width={sw} dash={ghost ? '7 7' : undefined} />
      {(!ghost || ghostAccessory) && (accessory === 'cap' || accessory === 'headset') && a > 0.01 && fill > 0.5 ? (
        <g opacity={a * (fill - 0.5) * 2} transform={liftT}>
          <AccessoryShape kind={accessory} j={j} pose={pose} color={accessoryColor} />
        </g>
      ) : null}
      {!ghost && morphTo && b > 0.01 ? (
        <g opacity={b} transform={`translate(${j.chest.x} ${j.chest.y}) scale(${0.7 + 0.3 * b}) translate(${-j.chest.x} ${-j.chest.y})`}>
          <AccessoryShape kind={morphTo} j={j} pose={pose} color={accessoryColor} />
        </g>
      ) : null}
      {holding ? <g transform={`translate(${j.handF.x} ${j.handF.y}) scale(${face} 1)`}>{holding}</g> : null}
      <DrawPath d={armF} progress={line} stroke={outline} width={limbW} />
      {fill > 0 ? <circle cx={j.handF.x} cy={j.handF.y} r={L.hand * fill} fill={outline} /> : null}
    </g>
  );
};

/** Height of a standing figure at scale 1 (feet to top of head). */
export const FIGURE_HEIGHT = 192;
