#!/usr/bin/env node
/**
 * Robot V3 MCP Server
 * Provides Claude with tools to control the robot
 */

import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import {
  CallToolRequestSchema,
  ListToolsRequestSchema,
} from "@modelcontextprotocol/sdk/types.js";

import { RobotApiClient } from "./utils/api-client.js";

// Import tools
import {
  senseTools,
  robotPerceive,
  robotLocate,
  perceiveSchema,
  locateSchema,
} from "./tools/sense.js";

import {
  moveTools,
  robotMove,
  robotNavigate,
  robotStop,
  robotTurn,
  robotMoveAdaptive,
  robotTurnAdaptive,
  robotExecuteAdaptive,
  robotGetAdaptiveParams,
  robotResetAdaptive,
  moveSchema,
  navigateSchema,
} from "./tools/move.js";

import {
  manipulateTools,
  robotGrab,
  robotPlace,
  robotArmMove,
  robotArmHome,
  robotGripperOpen,
  robotGripperClose,
  grabSchema,
  placeSchema,
  armMoveSchema,
} from "./tools/manipulate.js";

import {
  queryTools,
  robotStatus,
  robotHealth,
  robotEmergencyStop,
  robotResetEmergency,
} from "./tools/query.js";

// Configuration
const ROBOT_URL = process.env.ROBOT_URL || "http://raspberrypi.local:5000";

// Create API client
const robotClient = new RobotApiClient(ROBOT_URL);

// Create MCP server
const server = new Server(
  {
    name: "robot-v3-mcp",
    version: "1.0.0",
  },
  {
    capabilities: {
      tools: {},
    },
  }
);

// Combine all tools
const allTools = [
  ...senseTools,
  ...moveTools,
  ...manipulateTools,
  ...queryTools,
];

// Handle list tools request
server.setRequestHandler(ListToolsRequestSchema, async () => {
  return {
    tools: allTools,
  };
});

// Handle tool calls
server.setRequestHandler(CallToolRequestSchema, async (request) => {
  const { name, arguments: args } = request.params;

  try {
    let result: unknown;

    switch (name) {
      // Sense tools
      case "robot_perceive":
        result = await robotPerceive(robotClient, perceiveSchema.parse(args));
        break;
      case "robot_locate":
        result = await robotLocate(robotClient, locateSchema.parse(args));
        break;

      // Move tools
      case "robot_move":
        result = await robotMove(robotClient, moveSchema.parse(args));
        break;
      case "robot_navigate":
        result = await robotNavigate(robotClient, navigateSchema.parse(args));
        break;
      case "robot_stop":
        result = await robotStop(robotClient);
        break;
      case "robot_turn":
        result = await robotTurn(robotClient, args as { direction: "left" | "right"; speed?: number; degrees?: number });
        break;

      // Adaptive Speed/Turn tools
      case "robot_move_adaptive":
        result = await robotMoveAdaptive(robotClient, args as { duration?: number });
        break;
      case "robot_turn_adaptive":
        result = await robotTurnAdaptive(robotClient, args as { direction: "left" | "right" });
        break;
      case "robot_execute_adaptive":
        result = await robotExecuteAdaptive(robotClient);
        break;
      case "robot_get_adaptive_params":
        result = await robotGetAdaptiveParams(robotClient);
        break;
      case "robot_reset_adaptive":
        result = await robotResetAdaptive(robotClient);
        break;

      // Manipulate tools
      case "robot_grab":
        result = await robotGrab(robotClient, grabSchema.parse(args));
        break;
      case "robot_place":
        result = await robotPlace(robotClient, placeSchema.parse(args));
        break;
      case "robot_arm_move":
        result = await robotArmMove(robotClient, armMoveSchema.parse(args));
        break;
      case "robot_arm_home":
        result = await robotArmHome(robotClient);
        break;
      case "robot_gripper_open":
        result = await robotGripperOpen(robotClient, args as { width?: number });
        break;
      case "robot_gripper_close":
        result = await robotGripperClose(robotClient, args as { force?: number });
        break;

      // Query tools
      case "robot_status":
        result = await robotStatus(robotClient);
        break;
      case "robot_health":
        result = await robotHealth(robotClient);
        break;
      case "robot_emergency_stop":
        result = await robotEmergencyStop(robotClient);
        break;
      case "robot_reset_emergency":
        result = await robotResetEmergency(robotClient);
        break;

      default:
        throw new Error(`Unknown tool: ${name}`);
    }

    return {
      content: [
        {
          type: "text",
          text: JSON.stringify(result, null, 2),
        },
      ],
    };
  } catch (error) {
    const errorMessage = error instanceof Error ? error.message : "Unknown error";

    return {
      content: [
        {
          type: "text",
          text: JSON.stringify(
            {
              success: false,
              error: errorMessage,
            },
            null,
            2
          ),
        },
      ],
      isError: true,
    };
  }
});

// Start server
async function main() {
  console.error(`Robot V3 MCP Server starting...`);
  console.error(`Robot URL: ${ROBOT_URL}`);

  const transport = new StdioServerTransport();
  await server.connect(transport);

  console.error("Robot V3 MCP Server running");
}

main().catch((error) => {
  console.error("Server error:", error);
  process.exit(1);
});
