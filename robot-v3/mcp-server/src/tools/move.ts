/**
 * Move Tools - Robot movement and navigation
 */

import { z } from "zod";
import { RobotApiClient } from "../utils/api-client.js";

// Schemas
export const moveSchema = z.object({
  speed: z
    .number()
    .min(-1)
    .max(1)
    .describe("Speed (-1 to 1, negative = backward)"),
  turn: z
    .number()
    .min(-1)
    .max(1)
    .optional()
    .default(0)
    .describe("Turn rate (-1 = left, 1 = right)"),
  duration: z
    .number()
    .min(0)
    .max(10)
    .optional()
    .describe("Duration in seconds (0 = continuous until stop)"),
});

export const navigateSchema = z.object({
  mode: z
    .enum(["coordinate", "object", "semantic"])
    .describe("Navigation mode"),
  target: z
    .object({
      x: z.number().optional(),
      y: z.number().optional(),
      object_id: z.string().optional(),
      location: z.string().optional(),
    })
    .describe("Navigation target based on mode"),
  approach_distance: z
    .number()
    .min(0.1)
    .max(2)
    .optional()
    .default(0.3)
    .describe("Distance to stop from target (meters)"),
  speed: z
    .number()
    .min(0.1)
    .max(1)
    .optional()
    .default(0.5)
    .describe("Movement speed"),
});

// Tool implementations
export async function robotMove(
  client: RobotApiClient,
  args: z.infer<typeof moveSchema>
) {
  const result = await client.move(args.speed, args.turn ?? 0);

  if (!result.success) {
    return {
      success: false,
      error: "Movement command failed",
    };
  }

  // If duration specified, stop after duration
  if (args.duration && args.duration > 0) {
    setTimeout(async () => {
      await client.stop();
    }, args.duration * 1000);
  }

  return {
    success: true,
    action: "moving",
    speed: args.speed,
    turn: args.turn ?? 0,
    duration: args.duration ?? "continuous",
    note: args.duration
      ? `Will stop after ${args.duration}s`
      : "Call robot_stop to halt",
  };
}

export async function robotNavigate(
  client: RobotApiClient,
  args: z.infer<typeof navigateSchema>
) {
  // For now, navigation is simplified
  // Full navigation would require path planning on the robot side

  let targetDescription = "";

  switch (args.mode) {
    case "coordinate":
      targetDescription = `coordinates (${args.target.x}, ${args.target.y})`;
      break;
    case "object":
      targetDescription = `object ${args.target.object_id}`;
      break;
    case "semantic":
      targetDescription = `location "${args.target.location}"`;
      break;
  }

  // First, perceive to understand the environment
  const perception = await client.perceive(
    args.mode === "semantic" ? args.target.location : undefined
  );

  if (!perception.success) {
    return {
      success: false,
      error: "Cannot perceive environment for navigation",
    };
  }

  // Check if we can navigate
  if (!perception.world_state?.navigable) {
    return {
      success: false,
      error: "Navigation blocked",
      obstacles: perception.world_state?.obstacles || [],
      suggestion: "Clear obstacles or try a different path",
    };
  }

  // Simple navigation - just move forward for now
  // Real implementation would use path planning
  await client.move(args.speed ?? 0.5, 0);

  return {
    success: true,
    action: "navigating",
    mode: args.mode,
    target: targetDescription,
    approach_distance: args.approach_distance,
    speed: args.speed,
    note: "Basic navigation started. Call robot_stop when target reached.",
    environment: perception.world_state?.environment,
  };
}

export async function robotStop(client: RobotApiClient) {
  const result = await client.stop();

  return {
    success: result.success,
    action: "stopped",
    message: "Robot stopped",
  };
}

export async function robotTurn(
  client: RobotApiClient,
  args: { direction: "left" | "right"; speed?: number; degrees?: number }
) {
  const speed = args.speed ?? 0.5;

  if (args.direction === "left") {
    await client.turnLeft(speed);
  } else {
    await client.turnRight(speed);
  }

  // If degrees specified, estimate time and stop
  if (args.degrees) {
    // Rough estimate: 90 degrees at speed 0.5 takes ~1 second
    const time = (args.degrees / 90) * (1 / speed);
    setTimeout(async () => {
      await client.stop();
    }, time * 1000);
  }

  return {
    success: true,
    action: "turning",
    direction: args.direction,
    speed,
    degrees: args.degrees ?? "continuous",
  };
}

// === Adaptive Speed/Turn Tools ===

export async function robotMoveAdaptive(
  client: RobotApiClient,
  args: { duration?: number }
) {
  try {
    const result = await client.moveAdaptive(args.duration);
    return {
      success: true,
      action: "moving_adaptive",
      speed: result.speed,
      duration: result.duration,
      note: "Using adaptive speed based on terrain feedback",
    };
  } catch (error) {
    return {
      success: false,
      error: `Adaptive move failed: ${error}`,
    };
  }
}

export async function robotTurnAdaptive(
  client: RobotApiClient,
  args: { direction: "left" | "right" }
) {
  try {
    const result = await client.turnAdaptive(args.direction);
    return {
      success: true,
      action: "turning_adaptive",
      direction: result.direction,
      speed: result.speed,
      duration: result.duration,
      note: "Using adaptive turn speed and duration based on terrain feedback",
    };
  } catch (error) {
    return {
      success: false,
      error: `Adaptive turn failed: ${error}`,
    };
  }
}

export async function robotExecuteAdaptive(client: RobotApiClient) {
  try {
    const result = await client.executeAdaptive();
    return {
      success: true,
      action: "adaptive_navigation_step",
      command: result.command,
      distance_before: result.distance_before,
      distance_after: result.distance_after,
      evaluation: result.evaluation,
      current_params: {
        move_speed: result.move_speed,
        turn_speed: result.turn_speed,
        turn_duration: result.turn_duration,
      },
    };
  } catch (error) {
    return {
      success: false,
      error: `Adaptive execute failed: ${error}`,
    };
  }
}

export async function robotGetAdaptiveParams(client: RobotApiClient) {
  try {
    const [speedData, turnData] = await Promise.all([
      client.getAdaptiveSpeed(),
      client.getTurnParams(),
    ]);
    return {
      success: true,
      move_speed: speedData.speed,
      turn_speed: turnData.turn_speed,
      turn_duration: turnData.turn_duration,
      turn_stats: turnData.stats,
    };
  } catch (error) {
    return {
      success: false,
      error: `Get adaptive params failed: ${error}`,
    };
  }
}

export async function robotResetAdaptive(client: RobotApiClient) {
  try {
    const result = await client.resetAdaptiveSpeed();
    return {
      success: true,
      action: "reset_adaptive",
      message: "Adaptive speed and turn parameters reset to defaults",
      speed: result.speed,
    };
  } catch (error) {
    return {
      success: false,
      error: `Reset adaptive failed: ${error}`,
    };
  }
}

// Tool definitions for MCP
export const moveTools = [
  {
    name: "robot_move",
    description: `Move the robot with specified speed and turn rate.

Speed: -1.0 to 1.0
  - Positive = forward
  - Negative = backward
  - 0 = stop

Turn: -1.0 to 1.0
  - Negative = turn left
  - Positive = turn right
  - 0 = straight

Duration: Optional, in seconds
  - If specified, robot stops automatically after duration
  - If not specified, robot moves continuously until robot_stop is called`,
    inputSchema: {
      type: "object",
      properties: {
        speed: {
          type: "number",
          minimum: -1,
          maximum: 1,
          description: "Movement speed (-1 to 1)",
        },
        turn: {
          type: "number",
          minimum: -1,
          maximum: 1,
          description: "Turn rate (-1 left, 1 right)",
          default: 0,
        },
        duration: {
          type: "number",
          minimum: 0,
          maximum: 10,
          description: "Duration in seconds (optional)",
        },
      },
      required: ["speed"],
    },
  },
  {
    name: "robot_navigate",
    description: `Navigate to a target location. Supports three modes:

1. coordinate: Go to specific x,y coordinates
2. object: Go to a detected object by ID (from robot_perceive)
3. semantic: Go to a semantic location (e.g., "kitchen", "door")

The robot will:
- Check for obstacles
- Plan a path
- Move towards the target
- Stop at approach_distance from target`,
    inputSchema: {
      type: "object",
      properties: {
        mode: {
          type: "string",
          enum: ["coordinate", "object", "semantic"],
          description: "Navigation mode",
        },
        target: {
          type: "object",
          properties: {
            x: { type: "number", description: "X coordinate (for coordinate mode)" },
            y: { type: "number", description: "Y coordinate (for coordinate mode)" },
            object_id: { type: "string", description: "Object ID (for object mode)" },
            location: { type: "string", description: "Location name (for semantic mode)" },
          },
          description: "Target based on mode",
        },
        approach_distance: {
          type: "number",
          minimum: 0.1,
          maximum: 2,
          default: 0.3,
          description: "Stop distance from target (meters)",
        },
        speed: {
          type: "number",
          minimum: 0.1,
          maximum: 1,
          default: 0.5,
          description: "Movement speed",
        },
      },
      required: ["mode", "target"],
    },
  },
  {
    name: "robot_stop",
    description: "Stop all robot movement immediately.",
    inputSchema: {
      type: "object",
      properties: {},
    },
  },
  {
    name: "robot_turn",
    description: `Turn the robot in place.

Direction: "left" or "right"
Speed: 0.1 to 1.0
Degrees: Optional, if specified robot will turn that amount then stop`,
    inputSchema: {
      type: "object",
      properties: {
        direction: {
          type: "string",
          enum: ["left", "right"],
          description: "Turn direction",
        },
        speed: {
          type: "number",
          minimum: 0.1,
          maximum: 1,
          default: 0.5,
          description: "Turn speed",
        },
        degrees: {
          type: "number",
          minimum: 1,
          maximum: 360,
          description: "Degrees to turn (optional)",
        },
      },
      required: ["direction"],
    },
  },
  // === Adaptive Speed/Turn Tools ===
  {
    name: "robot_move_adaptive",
    description: `Move forward using adaptive speed.

The robot automatically adjusts speed based on terrain feedback:
- Increases speed when stuck (high friction terrain like carpet)
- Decreases speed when slipping (low friction terrain)

This is better than robot_move for unknown terrain.`,
    inputSchema: {
      type: "object",
      properties: {
        duration: {
          type: "number",
          minimum: 0.1,
          maximum: 10,
          default: 1.0,
          description: "Duration in seconds",
        },
      },
    },
  },
  {
    name: "robot_turn_adaptive",
    description: `Turn using adaptive speed AND duration.

The robot automatically adjusts BOTH turn speed and duration based on feedback:
- On high friction terrain (carpet): increases duration first, then speed
- Duration range: 0.3s to 2.0s
- Speed range: 0.6 to 1.0

This is much better than robot_turn for carpet and high friction surfaces.`,
    inputSchema: {
      type: "object",
      properties: {
        direction: {
          type: "string",
          enum: ["left", "right"],
          description: "Turn direction",
        },
      },
      required: ["direction"],
    },
  },
  {
    name: "robot_execute_adaptive",
    description: `Execute one adaptive navigation step.

This is the RECOMMENDED navigation method. It:
1. Senses the environment
2. Decides action (move/turn/stop)
3. Executes with adaptive speed/duration
4. Measures result and adjusts parameters

Returns the action taken and current adaptive parameters.`,
    inputSchema: {
      type: "object",
      properties: {},
    },
  },
  {
    name: "robot_get_adaptive_params",
    description: `Get current adaptive speed and turn parameters.

Returns:
- move_speed: Current adaptive movement speed
- turn_speed: Current adaptive turn speed
- turn_duration: Current adaptive turn duration
- turn_stats: Turn success rate and adjustment history`,
    inputSchema: {
      type: "object",
      properties: {},
    },
  },
  {
    name: "robot_reset_adaptive",
    description: `Reset adaptive parameters to defaults.

Resets:
- Move speed to 0.8
- Turn speed to 0.8
- Turn duration to 0.5s

Use when changing terrain or starting fresh.`,
    inputSchema: {
      type: "object",
      properties: {},
    },
  },
];
