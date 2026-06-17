/**
 * Sense Tools - Perception and understanding
 */

import { z } from "zod";
import { RobotApiClient } from "../utils/api-client.js";

// Schemas
export const perceiveSchema = z.object({
  focus: z
    .string()
    .optional()
    .describe("Focus hint for Gemini (e.g., 'red objects', 'obstacles')"),
  include_image: z
    .boolean()
    .optional()
    .default(false)
    .describe("Include base64 image in response"),
});

export const locateSchema = z.object({
  target: z
    .string()
    .describe("What to locate (e.g., 'red cup', 'nearest chair')"),
});

// Tool implementations
export async function robotPerceive(
  client: RobotApiClient,
  args: z.infer<typeof perceiveSchema>
) {
  const result = await client.perceive(args.focus, args.include_image);

  if (!result.success) {
    return {
      success: false,
      error: "Perception failed",
    };
  }

  // Format response for Claude
  const response = {
    success: true,
    timestamp: new Date(result.timestamp * 1000).toISOString(),

    // Scene understanding from Gemini
    scene_description: result.scene?.description || "No visual data available",

    // Detected objects
    objects: result.objects.map((obj) => ({
      id: obj.id,
      name: obj.name,
      description: obj.description,
      position: obj.position,
      graspable: obj.graspable,
      grasp_suggestion: obj.grasp_suggestion,
    })),

    // Robot state
    robot_position: result.position,
    robot_orientation: result.pose,

    // World state summary
    environment: result.world_state?.environment || {},
    obstacles: result.world_state?.obstacles || [],
    can_navigate: result.world_state?.navigable ?? true,

    // Actionable info
    hazards: result.scene?.hazards || [],
    navigation_suggestions: result.scene?.navigation_suggestions || [],

    confidence: result.confidence,
  };

  // Optionally include image
  if (args.include_image && result.image_base64) {
    (response as Record<string, unknown>).image_base64 = result.image_base64;
  }

  return response;
}

export async function robotLocate(
  client: RobotApiClient,
  args: z.infer<typeof locateSchema>
) {
  // Use perceive with focus on the target
  const result = await client.perceive(args.target, false);

  if (!result.success) {
    return {
      success: false,
      error: "Location failed",
    };
  }

  // Find matching objects
  const targetLower = args.target.toLowerCase();
  const matches = result.objects.filter(
    (obj) =>
      obj.name.toLowerCase().includes(targetLower) ||
      obj.description.toLowerCase().includes(targetLower)
  );

  if (matches.length === 0) {
    return {
      success: true,
      found: false,
      message: `Could not locate "${args.target}" in the current view`,
      scene_description: result.scene?.description,
      suggestion: "Try moving or rotating to get a different view",
    };
  }

  return {
    success: true,
    found: true,
    target: args.target,
    matches: matches.map((obj) => ({
      id: obj.id,
      name: obj.name,
      description: obj.description,
      position: obj.position,
      graspable: obj.graspable,
      grasp_suggestion: obj.grasp_suggestion,
    })),
    robot_position: result.position,
    approach_suggestions: result.scene?.navigation_suggestions || [],
  };
}

// Tool definitions for MCP
export const senseTools = [
  {
    name: "robot_perceive",
    description: `Get the robot's complete understanding of its environment.

This is the PRIMARY perception tool. It combines:
- Camera image capture
- Gemini AI scene understanding
- Object detection and identification
- Spatial relationship analysis
- Hazard identification
- Navigation suggestions

Call this FIRST when starting any task to understand the environment.

Returns:
- scene_description: Natural language description of what the robot sees
- objects: List of detected objects with positions and properties
- robot_position/orientation: Current robot pose
- obstacles: Detected obstacles with danger levels
- hazards: Potential dangers identified by Gemini
- navigation_suggestions: Suggested movement directions`,
    inputSchema: {
      type: "object",
      properties: {
        focus: {
          type: "string",
          description: "Optional focus hint (e.g., 'red objects', 'graspable items')",
        },
        include_image: {
          type: "boolean",
          description: "Include base64 image in response",
          default: false,
        },
      },
    },
  },
  {
    name: "robot_locate",
    description: `Locate a specific object or type of object in the environment.

Uses Gemini vision to find the specified target.

Args:
- target: What to find (e.g., "red cup", "nearest chair", "the door")

Returns:
- found: Whether the target was located
- matches: List of matching objects with positions
- approach_suggestions: How to approach the target`,
    inputSchema: {
      type: "object",
      properties: {
        target: {
          type: "string",
          description: "What to locate",
        },
      },
      required: ["target"],
    },
  },
];
