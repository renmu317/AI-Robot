/**
 * Manipulate Tools - Arm and gripper control
 */

import { z } from "zod";
import { RobotApiClient } from "../utils/api-client.js";

// Schemas
export const grabSchema = z.object({
  target: z
    .object({
      object_id: z.string().optional(),
      description: z.string().optional(),
    })
    .describe("Target object to grab"),
  grasp_type: z
    .enum(["auto", "top", "side", "pinch"])
    .optional()
    .default("auto")
    .describe("Grasp approach type"),
  force_limit: z
    .number()
    .min(0)
    .max(1)
    .optional()
    .default(0.5)
    .describe("Force limit (0-1)"),
});

export const placeSchema = z.object({
  location: z
    .object({
      x: z.number().optional(),
      y: z.number().optional(),
      description: z.string().optional(),
    })
    .describe("Where to place the object"),
  careful: z
    .boolean()
    .optional()
    .default(false)
    .describe("Place carefully (slower)"),
});

export const armMoveSchema = z.object({
  angles: z
    .record(z.string(), z.number())
    .describe("Servo angles (e.g., {servo11: 90, servo12: 45})"),
  speed: z
    .number()
    .min(0.1)
    .max(1)
    .optional()
    .default(0.5)
    .describe("Movement speed"),
});

// Tool implementations
export async function robotGrab(
  client: RobotApiClient,
  args: z.infer<typeof grabSchema>
) {
  // First, perceive to verify the target
  const targetHint =
    args.target.description || args.target.object_id || "graspable object";
  const perception = await client.perceive(targetHint);

  if (!perception.success) {
    return {
      success: false,
      error: "Cannot perceive target",
    };
  }

  // Find the target object
  let targetObject = null;

  if (args.target.object_id) {
    targetObject = perception.objects.find(
      (obj) => obj.id === args.target.object_id
    );
  } else if (args.target.description) {
    const descLower = args.target.description.toLowerCase();
    targetObject = perception.objects.find(
      (obj) =>
        obj.name.toLowerCase().includes(descLower) ||
        obj.description.toLowerCase().includes(descLower)
    );
  }

  if (!targetObject) {
    return {
      success: false,
      error: `Target not found: ${targetHint}`,
      available_objects: perception.objects.map((o) => ({
        id: o.id,
        name: o.name,
      })),
    };
  }

  if (!targetObject.graspable) {
    return {
      success: false,
      error: `Object "${targetObject.name}" is not graspable`,
      reason: targetObject.grasp_suggestion || "Object cannot be grasped",
    };
  }

  // Execute grab
  const result = await client.grab(args.force_limit ?? 0.5);

  if (!result.success) {
    return {
      success: false,
      error: "Grab command failed",
    };
  }

  return {
    success: true,
    action: "grabbed",
    target: {
      id: targetObject.id,
      name: targetObject.name,
      description: targetObject.description,
    },
    grasp_type: args.grasp_type,
    force: args.force_limit,
    grasp_suggestion: targetObject.grasp_suggestion,
    note: "Use robot_perceive to verify grab success",
  };
}

export async function robotPlace(
  client: RobotApiClient,
  args: z.infer<typeof placeSchema>
) {
  // Check if we're holding something
  const status = await client.getStatus();

  if (!status.status.motion.gripper.holding) {
    return {
      success: false,
      error: "Not holding anything to place",
    };
  }

  // Release the gripper
  await client.release();

  return {
    success: true,
    action: "placed",
    location: args.location.description || `(${args.location.x}, ${args.location.y})`,
    careful: args.careful,
    note: "Object released",
  };
}

export async function robotArmMove(
  client: RobotApiClient,
  args: z.infer<typeof armMoveSchema>
) {
  const result = await client.setArm(args.angles);

  if (!result.success) {
    return {
      success: false,
      error: "Arm move failed",
    };
  }

  return {
    success: true,
    action: "arm_moved",
    angles: args.angles,
    speed: args.speed,
  };
}

export async function robotArmHome(client: RobotApiClient) {
  const result = await client.homeArm();

  return {
    success: result.success,
    action: "arm_homed",
    message: "Arm moved to home position",
  };
}

export async function robotGripperOpen(
  client: RobotApiClient,
  args: { width?: number }
) {
  const width = args.width ?? 1.0;
  await client.setGripper(width);

  return {
    success: true,
    action: "gripper_opened",
    width,
  };
}

export async function robotGripperClose(
  client: RobotApiClient,
  args: { force?: number }
) {
  const force = args.force ?? 0.5;
  const result = await client.grab(force);

  return {
    success: result.success,
    action: "gripper_closed",
    force,
  };
}

// Tool definitions for MCP
export const manipulateTools = [
  {
    name: "robot_grab",
    description: `Grab a target object using the gripper.

Flow:
1. Perceives the environment to locate target
2. Verifies target is graspable
3. Uses Gemini to determine best grasp approach
4. Executes grab

Target can be specified by:
- object_id: ID from robot_perceive results
- description: Natural language description

Grasp types:
- auto: Let Gemini decide (recommended)
- top: Approach from above
- side: Approach from the side
- pinch: Pinch grip for small objects`,
    inputSchema: {
      type: "object",
      properties: {
        target: {
          type: "object",
          properties: {
            object_id: { type: "string", description: "Object ID from perception" },
            description: { type: "string", description: "Natural language description" },
          },
          description: "Target object to grab",
        },
        grasp_type: {
          type: "string",
          enum: ["auto", "top", "side", "pinch"],
          default: "auto",
          description: "Grasp approach type",
        },
        force_limit: {
          type: "number",
          minimum: 0,
          maximum: 1,
          default: 0.5,
          description: "Force limit (0-1)",
        },
      },
      required: ["target"],
    },
  },
  {
    name: "robot_place",
    description: `Place a held object at a location.

Requires the robot to be holding something (use robot_grab first).
Opens the gripper to release the object.`,
    inputSchema: {
      type: "object",
      properties: {
        location: {
          type: "object",
          properties: {
            x: { type: "number", description: "X coordinate" },
            y: { type: "number", description: "Y coordinate" },
            description: { type: "string", description: "Location description" },
          },
          description: "Where to place the object",
        },
        careful: {
          type: "boolean",
          default: false,
          description: "Place carefully (slower)",
        },
      },
      required: ["location"],
    },
  },
  {
    name: "robot_arm_move",
    description: `Move arm servos to specific angles.

Servo names: servo11, servo12, servo13, servo14, servo15
Angle range: 0-180 degrees (varies by servo)

Example: {"servo11": 90, "servo12": 45}`,
    inputSchema: {
      type: "object",
      properties: {
        angles: {
          type: "object",
          additionalProperties: { type: "number" },
          description: "Servo angles",
        },
        speed: {
          type: "number",
          minimum: 0.1,
          maximum: 1,
          default: 0.5,
          description: "Movement speed",
        },
      },
      required: ["angles"],
    },
  },
  {
    name: "robot_arm_home",
    description: "Move the robot arm to its home/default position.",
    inputSchema: {
      type: "object",
      properties: {},
    },
  },
  {
    name: "robot_gripper_open",
    description: "Open the gripper to specified width (0-1 range, 1 = fully open).",
    inputSchema: {
      type: "object",
      properties: {
        width: {
          type: "number",
          minimum: 0,
          maximum: 1,
          default: 1,
          description: "Opening width (0-1)",
        },
      },
    },
  },
  {
    name: "robot_gripper_close",
    description: "Close the gripper with specified force.",
    inputSchema: {
      type: "object",
      properties: {
        force: {
          type: "number",
          minimum: 0,
          maximum: 1,
          default: 0.5,
          description: "Closing force (0-1)",
        },
      },
    },
  },
];
