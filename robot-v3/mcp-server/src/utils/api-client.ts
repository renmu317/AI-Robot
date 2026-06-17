/**
 * Robot V3 API Client
 * Communicates with the robot runtime via HTTP
 */

import axios, { AxiosInstance, AxiosError } from "axios";
import type {
  PerceptionResult,
  RobotStatus,
  MoveParams,
  ArmParams,
  GrabParams,
} from "./types.js";

export class RobotApiClient {
  private client: AxiosInstance;
  private baseUrl: string;

  constructor(baseUrl: string = "http://raspberrypi.local:5000") {
    this.baseUrl = baseUrl;
    this.client = axios.create({
      baseURL: baseUrl,
      timeout: 30000, // 30s timeout for perception calls
      headers: {
        "Content-Type": "application/json",
      },
    });
  }

  private async request<T>(
    method: "get" | "post",
    endpoint: string,
    data?: unknown
  ): Promise<T> {
    try {
      const response =
        method === "get"
          ? await this.client.get(endpoint)
          : await this.client.post(endpoint, data);

      return response.data as T;
    } catch (error) {
      if (error instanceof AxiosError) {
        if (error.code === "ECONNREFUSED") {
          throw new Error(
            `Cannot connect to robot at ${this.baseUrl}. Is the robot running?`
          );
        }
        if (error.code === "ETIMEDOUT") {
          throw new Error(`Request to robot timed out`);
        }
        if (error.response) {
          throw new Error(
            `Robot API error: ${error.response.data?.error || error.message}`
          );
        }
      }
      throw error;
    }
  }

  // === Perception ===

  async perceive(focus?: string, includeImage = false): Promise<PerceptionResult> {
    return this.request<PerceptionResult>("post", "/perceive", {
      focus,
      include_image: includeImage,
    });
  }

  async quickLook(): Promise<{ has_image: boolean; orientation: { pitch: number; roll: number }; timestamp: number }> {
    return this.request("get", "/quick_look");
  }

  // === Motion - Base ===

  async move(speed: number, turn = 0): Promise<{ success: boolean }> {
    return this.request("post", "/move", { speed, turn });
  }

  async forward(speed = 0.5): Promise<{ success: boolean }> {
    return this.request("post", "/forward", { speed });
  }

  async backward(speed = 0.5): Promise<{ success: boolean }> {
    return this.request("post", "/backward", { speed });
  }

  async turnLeft(speed = 0.5): Promise<{ success: boolean }> {
    return this.request("post", "/turn", { direction: "left", speed });
  }

  async turnRight(speed = 0.5): Promise<{ success: boolean }> {
    return this.request("post", "/turn", { direction: "right", speed });
  }

  async stop(): Promise<{ success: boolean }> {
    return this.request("post", "/stop", {});
  }

  // === Motion - Arm ===

  async setArm(angles: Record<string, number>): Promise<{ success: boolean }> {
    return this.request("post", "/arm", { angles });
  }

  async homeArm(): Promise<{ success: boolean }> {
    return this.request("post", "/arm/home", {});
  }

  // === Motion - Gripper ===

  async grab(force = 0.5): Promise<{ success: boolean }> {
    return this.request("post", "/grab", { force });
  }

  async release(): Promise<{ success: boolean }> {
    return this.request("post", "/release", {});
  }

  async setGripper(width: number): Promise<{ success: boolean }> {
    return this.request("post", "/gripper", { width });
  }

  // === Safety ===

  async emergencyStop(): Promise<{ success: boolean; message: string }> {
    return this.request("post", "/emergency_stop", {});
  }

  async resetEmergency(): Promise<{ success: boolean }> {
    return this.request("post", "/reset_emergency", {});
  }

  // === Status ===

  async getStatus(): Promise<{ success: boolean; status: RobotStatus }> {
    return this.request("get", "/status");
  }

  async healthCheck(): Promise<{ status: string; running: boolean }> {
    return this.request("get", "/health");
  }

  // === Connection Test ===

  async testConnection(): Promise<boolean> {
    try {
      await this.healthCheck();
      return true;
    } catch {
      return false;
    }
  }

  // === Adaptive Speed/Turn Control ===

  async getAdaptiveSpeed(): Promise<{ status: string; speed: Record<string, unknown> }> {
    return this.request("get", "/nav/adaptive_speed");
  }

  async getTurnParams(): Promise<{
    status: string;
    turn_speed: number;
    turn_duration: number;
    stats: Record<string, unknown>;
  }> {
    return this.request("get", "/nav/turn_params");
  }

  async evaluateTurn(
    distanceBefore: number,
    distanceAfter: number,
    direction?: string
  ): Promise<{
    status: string;
    success: boolean;
    distance_change: number;
    adjusted: boolean;
    turn_speed: number;
    turn_duration: number;
    reason: string;
  }> {
    return this.request("post", "/nav/evaluate_turn", {
      distance_before: distanceBefore,
      distance_after: distanceAfter,
      direction: direction || "unknown",
    });
  }

  async executeAdaptive(): Promise<{
    status: string;
    command: Record<string, unknown>;
    distance_before: number;
    distance_after: number;
    evaluation: Record<string, unknown>;
    move_speed: number;
    turn_speed: number;
    turn_duration: number;
  }> {
    return this.request("post", "/nav/execute_adaptive");
  }

  async resetAdaptiveSpeed(): Promise<{ status: string; speed: number }> {
    return this.request("post", "/nav/adaptive_speed/reset");
  }

  async moveAdaptive(duration?: number): Promise<{
    status: string;
    speed: number;
    duration: number;
  }> {
    // Get adaptive speed and use it for movement
    const speedData = await this.getAdaptiveSpeed();
    const speed = (speedData.speed as { current_speed?: number })?.current_speed ?? 0.8;
    return this.request("post", "/move", { speed, duration: duration ?? 1.0 });
  }

  async turnAdaptive(
    direction: "left" | "right"
  ): Promise<{
    status: string;
    direction: string;
    speed: number;
    duration: number;
  }> {
    // Get adaptive turn params and use them
    const turnData = await this.getTurnParams();
    const speed = turnData.turn_speed ?? 0.8;
    const duration = turnData.turn_duration ?? 0.5;
    return this.request("post", "/turn", { direction, speed, duration });
  }
}

// Default client instance
export const robotApi = new RobotApiClient();
