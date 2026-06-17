/**
 * Robot V3 MCP Server Types
 */

// === Perception Types ===

export interface DetectedObject {
  id: string;
  name: string;
  description: string;
  position: {
    relative: string;
    estimated_distance: string;
    x?: number;
    y?: number;
    z?: number;
  };
  size: string;
  graspable: boolean;
  grasp_suggestion?: string;
  confidence: number;
}

export interface SceneUnderstanding {
  description: string;
  objects: DetectedObject[];
  spatial_relations: string[];
  hazards: string[];
  navigation_suggestions: string[];
}

export interface PerceptionResult {
  success: boolean;
  timestamp: number;
  scene: SceneUnderstanding | null;
  objects: DetectedObject[];
  world_state: WorldState | null;
  pose: {
    pitch: number;
    roll: number;
    yaw: number;
  };
  position: {
    x: number;
    y: number;
    z: number;
  };
  confidence: number;
  image_base64?: string;
}

export interface WorldState {
  robot: {
    position: { x: number; y: number; yaw: number };
    orientation: { pitch: number; roll: number };
    status: string;
  };
  environment: {
    description: string;
    hazards: string[];
  };
  objects: DetectedObject[];
  obstacles: Obstacle[];
  navigable: boolean;
}

export interface Obstacle {
  direction: string;
  distance: number;
  danger: "high" | "medium" | "low";
}

// === Motion Types ===

export interface MoveParams {
  speed: number;
  turn?: number;
}

export interface NavigateParams {
  mode: "coordinate" | "object" | "semantic";
  target: {
    x?: number;
    y?: number;
    object_id?: string;
    location?: string;
  };
  approach_distance?: number;
  speed?: number;
}

export interface GrabParams {
  target: {
    object_id?: string;
    description?: string;
  };
  grasp_type?: "auto" | "top" | "side" | "pinch";
  force_limit?: number;
}

export interface ArmParams {
  angles: Record<string, number>;
}

// === Status Types ===

export interface MotionStatus {
  base: {
    left_speed: number;
    right_speed: number;
    max_speed: number;
    initialized: boolean;
  };
  arm: {
    initialized: boolean;
    enabled: boolean;
    servos: string[];
    angles: Record<string, number>;
  };
  gripper: {
    enabled: boolean;
    position: number;
    width_meters: number;
    holding: boolean;
  };
  emergency_stopped: boolean;
  initialized: boolean;
}

export interface SafetyStatus {
  level: "safe" | "caution" | "warning" | "danger" | "emergency";
  score: number;
  can_move: boolean;
  can_manipulate: boolean;
  violations: string[];
  message: string;
}

export interface RobotStatus {
  motion: MotionStatus;
  safety: SafetyStatus;
  running: boolean;
}

// === API Response Types ===

export interface ApiResponse<T = unknown> {
  success: boolean;
  error?: string;
  data?: T;
}
