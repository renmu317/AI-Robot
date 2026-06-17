/**
 * Query Tools - Status and information queries
 */

import { RobotApiClient } from "../utils/api-client.js";

// Tool implementations
export async function robotStatus(client: RobotApiClient) {
  try {
    const response = await client.getStatus();

    if (!response.success) {
      return {
        success: false,
        error: "Failed to get status",
      };
    }

    const status = response.status;

    return {
      success: true,

      // Overall state
      running: status.running,
      emergency_stopped: status.motion.emergency_stopped,

      // Safety
      safety: {
        level: status.safety.level,
        score: status.safety.score,
        can_move: status.safety.can_move,
        can_manipulate: status.safety.can_manipulate,
        violations: status.safety.violations,
        message: status.safety.message,
      },

      // Motion
      base: {
        initialized: status.motion.base.initialized,
        current_speed: {
          left: status.motion.base.left_speed,
          right: status.motion.base.right_speed,
        },
        max_speed: status.motion.base.max_speed,
      },

      arm: {
        initialized: status.motion.arm.initialized,
        enabled: status.motion.arm.enabled,
        servos: status.motion.arm.servos,
        current_angles: status.motion.arm.angles,
      },

      gripper: {
        enabled: status.motion.gripper.enabled,
        position: status.motion.gripper.position,
        width_meters: status.motion.gripper.width_meters,
        holding: status.motion.gripper.holding,
      },
    };
  } catch (error) {
    return {
      success: false,
      error: error instanceof Error ? error.message : "Unknown error",
      connected: false,
    };
  }
}

export async function robotHealth(client: RobotApiClient) {
  try {
    const health = await client.healthCheck();
    const connected = await client.testConnection();

    return {
      success: true,
      connected,
      status: health.status,
      running: health.running,
    };
  } catch (error) {
    return {
      success: false,
      connected: false,
      error: error instanceof Error ? error.message : "Cannot connect to robot",
    };
  }
}

export async function robotEmergencyStop(client: RobotApiClient) {
  const result = await client.emergencyStop();

  return {
    success: result.success,
    action: "emergency_stop",
    message: result.message,
    warning: "All motion stopped. Use robot_reset_emergency to resume.",
  };
}

export async function robotResetEmergency(client: RobotApiClient) {
  const result = await client.resetEmergency();

  return {
    success: result.success,
    action: "emergency_reset",
    message: "Emergency stop cleared. Robot can move again.",
  };
}

// Tool definitions for MCP
export const queryTools = [
  {
    name: "robot_status",
    description: `Get comprehensive robot status.

Returns:
- running: Whether robot is active
- emergency_stopped: Emergency stop state
- safety: Safety level, score, and any violations
- base: Motor initialization and current speeds
- arm: Servo states and current angles
- gripper: Position, width, and holding state

Use this to check robot state before operations.`,
    inputSchema: {
      type: "object",
      properties: {},
    },
  },
  {
    name: "robot_health",
    description: `Quick health check for robot connection.

Returns:
- connected: Whether robot is reachable
- status: Health status ("ok" or error)
- running: Whether robot runtime is active

Use this to verify robot is accessible before other operations.`,
    inputSchema: {
      type: "object",
      properties: {},
    },
  },
  {
    name: "robot_emergency_stop",
    description: `Trigger emergency stop - immediately halts ALL motion.

Use in case of:
- Imminent collision
- Unexpected behavior
- Safety concerns

After triggering, use robot_reset_emergency to resume operations.`,
    inputSchema: {
      type: "object",
      properties: {},
    },
  },
  {
    name: "robot_reset_emergency",
    description: `Reset emergency stop state.

Call this after robot_emergency_stop to allow motion again.
Only call when it's safe to resume operations.`,
    inputSchema: {
      type: "object",
      properties: {},
    },
  },
];
