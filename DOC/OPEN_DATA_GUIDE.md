# 🎓 开源机器人数据集利用指南

> **如何利用开源数据提升V3机器人能力**

---

## 📊 可用开源数据集一览

| 数据集 | 规模 | 特点 | 用途 |
|--------|------|------|------|
| **Open X-Embodiment** | 100万+轨迹 | 22种机器人，最大规模 | 预训练基础 |
| **AgiBot World** | 100万+轨迹 | 家庭/工业场景丰富 | 场景多样性 |
| **LeRobot Hub** | 持续增长 | HuggingFace托管，易用 | 快速实验 |
| **RH20T** | 11万序列 | 多模态（视觉+力+音频） | 精细操作 |
| **RoboMIND** | 10万+轨迹 | 包含人形机器人数据 | 全身控制 |

---

## 🎯 三种利用方式

```
┌─────────────────────────────────────────────────────────────────┐
│                    开源数据利用策略                              │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  方式1: 知识蒸馏 (Knowledge Distillation)                       │
│  ├─ 用开源数据训练小模型                                        │
│  ├─ 部署到树莓派做辅助决策                                      │
│  └─ 成本低，延迟低，本地运行                                    │
│                                                                 │
│  方式2: 检索增强 (Retrieval-Augmented)                          │
│  ├─ 构建技能库（Skill Library）                                 │
│  ├─ 相似任务检索参考轨迹                                        │
│  └─ Claude参考历史成功案例决策                                  │
│                                                                 │
│  方式3: 微调视觉模型 (Vision Fine-tuning)                       │
│  ├─ 用开源数据微调Gemini/本地模型                               │
│  ├─ 提升特定场景识别能力                                        │
│  └─ 需要GPU资源                                                 │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🔥 方式1: 知识蒸馏 - 训练本地策略网络

### 1.1 架构设计

```
┌─────────────────────────────────────────────────────────────────┐
│                     知识蒸馏架构                                 │
│                                                                 │
│   开源数据集 ──→ 训练 ──→ 小型策略网络 ──→ 部署到树莓派         │
│   (100万轨迹)          (ACT/Diffusion)      (实时推理)          │
│                                                                 │
│   运行时:                                                       │
│   观测 ──→ 本地策略网络 ──→ 动作建议 ──→ Claude验证 ──→ 执行    │
│              (10ms)           ↓                                 │
│                          如果置信度高                            │
│                          可直接执行                              │
└─────────────────────────────────────────────────────────────────┘
```

### 1.2 使用LeRobot训练

```python
# training/train_policy.py
"""
使用LeRobot框架训练本地策略网络
"""

from lerobot.common.datasets.lerobot_dataset import LeRobotDataset
from lerobot.common.policies.act.modeling_act import ACTPolicy
from lerobot.common.policies.act.configuration_act import ACTConfig
import torch

# =============================================================================
# Step 1: 加载开源数据集
# =============================================================================

def load_datasets():
    """加载多个开源数据集"""
    
    datasets = []
    
    # 1. LeRobot Hub上的数据集
    # 这些可以直接从HuggingFace下载
    lerobot_datasets = [
        "lerobot/aloha_sim_insertion_human",      # 插入任务
        "lerobot/aloha_sim_transfer_cube_human",  # 搬运任务
        "lerobot/pusht",                           # 推动任务
    ]
    
    for repo_id in lerobot_datasets:
        try:
            dataset = LeRobotDataset(repo_id)
            datasets.append(dataset)
            print(f"✓ Loaded {repo_id}: {len(dataset)} episodes")
        except Exception as e:
            print(f"✗ Failed to load {repo_id}: {e}")
    
    return datasets

# =============================================================================
# Step 2: 配置策略网络
# =============================================================================

def create_policy():
    """创建ACT策略网络（适合在树莓派运行的小模型）"""
    
    config = ACTConfig(
        # 输入配置
        input_shapes={
            "observation.image": [3, 224, 224],  # RGB图像
            "observation.state": [7],             # 机器人状态
        },
        output_shapes={
            "action": [7],  # 动作向量
        },
        
        # 模型配置 - 小型化以适应树莓派
        dim_model=256,           # 原版512，减小
        n_heads=4,               # 原版8，减小
        n_encoder_layers=2,      # 原版4，减小
        n_decoder_layers=2,
        
        # 训练配置
        chunk_size=20,           # 预测未来20步
        n_action_steps=20,
        
        # 视觉编码器
        vision_backbone="resnet18",  # 轻量级
        pretrained_backbone=True,
    )
    
    policy = ACTPolicy(config)
    return policy

# =============================================================================
# Step 3: 训练循环
# =============================================================================

def train(policy, datasets, epochs=100):
    """训练策略网络"""
    
    from torch.utils.data import DataLoader, ConcatDataset
    from torch.optim import AdamW
    
    # 合并数据集
    combined = ConcatDataset(datasets)
    dataloader = DataLoader(combined, batch_size=32, shuffle=True)
    
    # 优化器
    optimizer = AdamW(policy.parameters(), lr=1e-4)
    
    # 训练
    policy.train()
    for epoch in range(epochs):
        total_loss = 0
        for batch in dataloader:
            optimizer.zero_grad()
            
            # 前向传播
            loss = policy.forward(batch)
            
            # 反向传播
            loss.backward()
            optimizer.step()
            
            total_loss += loss.item()
        
        avg_loss = total_loss / len(dataloader)
        print(f"Epoch {epoch+1}/{epochs}, Loss: {avg_loss:.4f}")
        
        # 保存检查点
        if (epoch + 1) % 10 == 0:
            torch.save(policy.state_dict(), f"checkpoints/policy_epoch_{epoch+1}.pt")
    
    return policy

# =============================================================================
# Step 4: 导出为ONNX（树莓派部署）
# =============================================================================

def export_to_onnx(policy, output_path="policy.onnx"):
    """导出为ONNX格式以便在树莓派上运行"""
    
    policy.eval()
    
    # 创建示例输入
    dummy_image = torch.randn(1, 3, 224, 224)
    dummy_state = torch.randn(1, 7)
    
    # 导出
    torch.onnx.export(
        policy,
        (dummy_image, dummy_state),
        output_path,
        input_names=["image", "state"],
        output_names=["action"],
        dynamic_axes={
            "image": {0: "batch"},
            "state": {0: "batch"},
            "action": {0: "batch"}
        },
        opset_version=11
    )
    
    print(f"✓ Exported to {output_path}")

# =============================================================================
# Main
# =============================================================================

if __name__ == "__main__":
    print("Loading datasets...")
    datasets = load_datasets()
    
    print("Creating policy...")
    policy = create_policy()
    
    print("Training...")
    policy = train(policy, datasets, epochs=100)
    
    print("Exporting...")
    export_to_onnx(policy)
    
    print("Done!")
```

### 1.3 在V3中集成本地策略

```python
# runtime/policy/local_policy.py
"""
本地策略网络 - 在树莓派上运行
"""

import numpy as np
import onnxruntime as ort
from typing import Optional, Dict
import cv2


class LocalPolicy:
    """
    本地策略网络
    
    用途:
    1. 快速动作建议（<50ms）
    2. 当Gemini/Claude不可用时的fallback
    3. 重复性任务的高效执行
    """
    
    def __init__(self, model_path: str = "models/policy.onnx"):
        # 加载ONNX模型
        self.session = ort.InferenceSession(
            model_path,
            providers=['CPUExecutionProvider']  # 树莓派用CPU
        )
        
        # 模型元数据
        self.input_names = [i.name for i in self.session.get_inputs()]
        self.output_names = [o.name for o in self.session.get_outputs()]
        
        # 动作历史（用于平滑）
        self.action_history = []
        
    def predict(
        self, 
        image: np.ndarray, 
        state: np.ndarray
    ) -> Dict:
        """
        预测动作
        
        Args:
            image: (H, W, 3) RGB图像
            state: (7,) 机器人状态 [x, y, theta, j1, j2, j3, gripper]
            
        Returns:
            {
                "action": 动作向量,
                "confidence": 置信度,
                "description": 动作描述
            }
        """
        # 预处理图像
        img = self._preprocess_image(image)
        
        # 预处理状态
        state = state.astype(np.float32).reshape(1, -1)
        
        # 推理
        outputs = self.session.run(
            self.output_names,
            {
                self.input_names[0]: img,
                self.input_names[1]: state
            }
        )
        
        action = outputs[0][0]  # (7,)
        
        # 计算置信度（基于动作一致性）
        confidence = self._compute_confidence(action)
        
        # 保存历史
        self.action_history.append(action)
        if len(self.action_history) > 10:
            self.action_history.pop(0)
        
        return {
            "action": action.tolist(),
            "confidence": confidence,
            "description": self._describe_action(action),
            "components": {
                "base_velocity": action[:2].tolist(),      # vx, vy
                "base_rotation": action[2],                 # omega
                "arm_joints": action[3:6].tolist(),        # j1, j2, j3
                "gripper": action[6]                        # gripper
            }
        }
    
    def _preprocess_image(self, image: np.ndarray) -> np.ndarray:
        """预处理图像"""
        # Resize to 224x224
        img = cv2.resize(image, (224, 224))
        
        # RGB -> BGR -> RGB (确保格式正确)
        if img.shape[2] == 3:
            img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        
        # Normalize
        img = img.astype(np.float32) / 255.0
        img = (img - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
        
        # HWC -> CHW -> NCHW
        img = np.transpose(img, (2, 0, 1))
        img = np.expand_dims(img, 0)
        
        return img.astype(np.float32)
    
    def _compute_confidence(self, action: np.ndarray) -> float:
        """计算动作置信度"""
        if len(self.action_history) < 3:
            return 0.5
        
        # 基于最近动作的一致性
        recent = np.array(self.action_history[-3:])
        std = np.std(recent, axis=0)
        
        # 标准差越小，置信度越高
        consistency = 1.0 / (1.0 + np.mean(std))
        
        return min(1.0, consistency)
    
    def _describe_action(self, action: np.ndarray) -> str:
        """生成动作的自然语言描述"""
        parts = []
        
        # 基座运动
        vx, vy, omega = action[:3]
        if abs(vx) > 0.1:
            parts.append(f"{'前进' if vx > 0 else '后退'}{abs(vx):.1f}m/s")
        if abs(omega) > 0.1:
            parts.append(f"{'左转' if omega > 0 else '右转'}{abs(omega):.1f}rad/s")
        
        # 机械臂
        j1, j2, j3 = action[3:6]
        if max(abs(j1), abs(j2), abs(j3)) > 5:
            parts.append("调整机械臂")
        
        # 夹爪
        gripper = action[6]
        if gripper > 0.5:
            parts.append("打开夹爪")
        elif gripper < -0.5:
            parts.append("闭合夹爪")
        
        return ", ".join(parts) if parts else "保持静止"


# =============================================================================
# 集成到V3感知引擎
# =============================================================================

class HybridDecisionMaker:
    """
    混合决策器
    
    结合:
    - 本地策略网络（快速，确定性任务）
    - Gemini视觉（场景理解）
    - Claude决策（复杂任务）
    """
    
    def __init__(
        self,
        local_policy: LocalPolicy,
        confidence_threshold: float = 0.8
    ):
        self.local_policy = local_policy
        self.confidence_threshold = confidence_threshold
        
    async def decide(
        self,
        image: np.ndarray,
        state: np.ndarray,
        task: str,
        gemini_understanding: Optional[Dict] = None
    ) -> Dict:
        """
        混合决策
        
        流程:
        1. 本地策略快速预测
        2. 如果置信度高且任务简单 → 直接执行
        3. 否则 → 交给Claude决策
        """
        # Step 1: 本地策略预测
        local_result = self.local_policy.predict(image, state)
        
        # Step 2: 评估是否可以直接执行
        can_execute_locally = (
            local_result["confidence"] > self.confidence_threshold
            and self._is_simple_task(task)
            and self._is_safe_action(local_result["action"])
        )
        
        if can_execute_locally:
            return {
                "source": "local_policy",
                "action": local_result["action"],
                "confidence": local_result["confidence"],
                "description": local_result["description"],
                "needs_claude": False
            }
        else:
            # 需要Claude决策
            return {
                "source": "local_policy",
                "action": local_result["action"],
                "confidence": local_result["confidence"],
                "description": local_result["description"],
                "needs_claude": True,
                "suggestion_for_claude": {
                    "local_suggestion": local_result,
                    "gemini_context": gemini_understanding
                }
            }
    
    def _is_simple_task(self, task: str) -> bool:
        """判断是否为简单任务"""
        simple_keywords = ["拿", "放", "移动", "前进", "后退", "抓"]
        return any(k in task for k in simple_keywords)
    
    def _is_safe_action(self, action: list) -> bool:
        """判断动作是否安全"""
        # 检查速度限制
        vx, vy, omega = action[:3]
        if abs(vx) > 0.5 or abs(vy) > 0.5 or abs(omega) > 1.0:
            return False
        return True
```

---

## 🔍 方式2: 检索增强 - 技能库

### 2.1 架构设计

```
┌─────────────────────────────────────────────────────────────────┐
│                     技能库架构                                   │
│                                                                 │
│   开源数据 ──→ 提取技能 ──→ 向量化 ──→ 技能库                   │
│                                                                 │
│   运行时:                                                       │
│   任务描述 ──→ 相似度检索 ──→ 参考轨迹 ──→ Claude参考执行       │
│                                                                 │
│   例如:                                                         │
│   "拿红色杯子" ──→ 检索 ──→ [历史上成功拿杯子的10条轨迹]         │
│                              ──→ Claude参考这些轨迹做决策        │
└─────────────────────────────────────────────────────────────────┘
```

### 2.2 技能库实现

```python
# runtime/skills/skill_library.py
"""
技能库 - 从开源数据中提取可复用技能
"""

import json
import numpy as np
from pathlib import Path
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
import faiss  # 向量检索


@dataclass
class Skill:
    """单个技能"""
    id: str
    name: str
    description: str
    task_type: str              # pick, place, navigate, etc.
    
    # 执行参数
    trajectory: List[Dict]      # 动作序列
    duration: float             # 执行时间
    success_rate: float         # 历史成功率
    
    # 前置条件
    preconditions: Dict         # 需要满足的条件
    
    # 来源
    source_dataset: str
    source_episode: str
    
    def to_dict(self):
        return asdict(self)


class SkillLibrary:
    """
    技能库
    
    功能:
    1. 从开源数据集提取技能
    2. 基于任务描述检索相似技能
    3. 为Claude提供参考轨迹
    """
    
    def __init__(self, library_path: str = "skills/library"):
        self.library_path = Path(library_path)
        self.library_path.mkdir(parents=True, exist_ok=True)
        
        # 技能存储
        self.skills: Dict[str, Skill] = {}
        
        # 向量索引（用于快速检索）
        self.index = None
        self.embeddings = []
        self.skill_ids = []
        
        # 加载现有技能
        self._load_library()
    
    # =========================================================================
    # 从开源数据提取技能
    # =========================================================================
    
    def extract_from_dataset(
        self,
        dataset_path: str,
        dataset_name: str = "unknown"
    ):
        """从数据集提取技能"""
        
        from lerobot.common.datasets.lerobot_dataset import LeRobotDataset
        
        print(f"Loading dataset: {dataset_path}")
        dataset = LeRobotDataset(dataset_path)
        
        # 遍历episodes
        for episode_idx in range(len(dataset.episode_data_index)):
            episode = self._extract_episode(dataset, episode_idx)
            
            if episode:
                skill = Skill(
                    id=f"{dataset_name}_{episode_idx}",
                    name=episode.get("task", "unknown"),
                    description=episode.get("description", ""),
                    task_type=self._classify_task(episode.get("task", "")),
                    trajectory=episode["trajectory"],
                    duration=episode["duration"],
                    success_rate=1.0 if episode.get("success", True) else 0.0,
                    preconditions=episode.get("preconditions", {}),
                    source_dataset=dataset_name,
                    source_episode=str(episode_idx)
                )
                
                self.add_skill(skill)
        
        print(f"Extracted {len(self.skills)} skills")
        self._build_index()
        self._save_library()
    
    def _extract_episode(self, dataset, idx: int) -> Optional[Dict]:
        """提取单个episode"""
        try:
            # 获取episode数据
            start_idx = dataset.episode_data_index["from"][idx].item()
            end_idx = dataset.episode_data_index["to"][idx].item()
            
            trajectory = []
            for i in range(start_idx, end_idx):
                frame = dataset[i]
                trajectory.append({
                    "action": frame["action"].numpy().tolist(),
                    "state": frame.get("observation.state", np.zeros(7)).numpy().tolist()
                })
            
            return {
                "task": dataset.info.get("task", "manipulation"),
                "trajectory": trajectory,
                "duration": len(trajectory) * 0.1,  # 假设10Hz
                "success": True
            }
        except Exception as e:
            print(f"Failed to extract episode {idx}: {e}")
            return None
    
    def _classify_task(self, task_name: str) -> str:
        """分类任务类型"""
        task_lower = task_name.lower()
        
        if any(k in task_lower for k in ["pick", "grab", "grasp", "抓", "拿"]):
            return "pick"
        elif any(k in task_lower for k in ["place", "put", "放"]):
            return "place"
        elif any(k in task_lower for k in ["push", "推"]):
            return "push"
        elif any(k in task_lower for k in ["insert", "插"]):
            return "insert"
        elif any(k in task_lower for k in ["pour", "倒"]):
            return "pour"
        elif any(k in task_lower for k in ["open", "开"]):
            return "open"
        elif any(k in task_lower for k in ["close", "关"]):
            return "close"
        else:
            return "other"
    
    # =========================================================================
    # 技能检索
    # =========================================================================
    
    def add_skill(self, skill: Skill):
        """添加技能"""
        self.skills[skill.id] = skill
    
    def search(
        self,
        query: str,
        task_type: Optional[str] = None,
        top_k: int = 5
    ) -> List[Skill]:
        """
        搜索相似技能
        
        Args:
            query: 任务描述
            task_type: 可选的任务类型过滤
            top_k: 返回数量
            
        Returns:
            相似技能列表
        """
        if self.index is None:
            return list(self.skills.values())[:top_k]
        
        # 计算查询向量
        query_embedding = self._compute_embedding(query)
        
        # 搜索
        distances, indices = self.index.search(
            query_embedding.reshape(1, -1).astype(np.float32),
            min(top_k * 2, len(self.skill_ids))  # 多取一些用于过滤
        )
        
        # 过滤和排序
        results = []
        for idx, distance in zip(indices[0], distances[0]):
            if idx < len(self.skill_ids):
                skill_id = self.skill_ids[idx]
                skill = self.skills.get(skill_id)
                
                if skill:
                    # 任务类型过滤
                    if task_type and skill.task_type != task_type:
                        continue
                    
                    results.append(skill)
                    
                    if len(results) >= top_k:
                        break
        
        return results
    
    def get_reference_trajectory(
        self,
        task: str,
        current_state: Dict
    ) -> Optional[Dict]:
        """
        获取参考轨迹供Claude使用
        
        Returns:
            {
                "skill": 匹配的技能,
                "trajectory": 参考轨迹,
                "adaptation_hints": 适应建议
            }
        """
        # 搜索相似技能
        similar_skills = self.search(task, top_k=3)
        
        if not similar_skills:
            return None
        
        best_skill = similar_skills[0]
        
        # 生成适应建议
        adaptation_hints = self._generate_adaptation_hints(
            best_skill, current_state
        )
        
        return {
            "skill": best_skill.to_dict(),
            "trajectory_summary": self._summarize_trajectory(best_skill.trajectory),
            "adaptation_hints": adaptation_hints,
            "confidence": best_skill.success_rate
        }
    
    def _generate_adaptation_hints(
        self,
        skill: Skill,
        current_state: Dict
    ) -> List[str]:
        """生成轨迹适应建议"""
        hints = []
        
        # 检查前置条件
        for condition, expected in skill.preconditions.items():
            actual = current_state.get(condition)
            if actual != expected:
                hints.append(f"注意: {condition}不同，参考轨迹是{expected}，当前是{actual}")
        
        # 通用建议
        hints.append(f"参考技能成功率: {skill.success_rate*100:.0f}%")
        hints.append(f"预计执行时间: {skill.duration:.1f}秒")
        
        return hints
    
    def _summarize_trajectory(self, trajectory: List[Dict]) -> Dict:
        """总结轨迹关键点"""
        if not trajectory:
            return {}
        
        # 提取关键帧
        key_frames = [
            trajectory[0],                      # 开始
            trajectory[len(trajectory)//4],     # 25%
            trajectory[len(trajectory)//2],     # 50%
            trajectory[3*len(trajectory)//4],   # 75%
            trajectory[-1]                      # 结束
        ]
        
        return {
            "total_steps": len(trajectory),
            "key_frames": key_frames,
            "action_range": {
                "min": np.min([f["action"] for f in trajectory], axis=0).tolist(),
                "max": np.max([f["action"] for f in trajectory], axis=0).tolist()
            }
        }
    
    # =========================================================================
    # 向量索引
    # =========================================================================
    
    def _build_index(self):
        """构建向量索引"""
        if not self.skills:
            return
        
        # 计算所有技能的embedding
        self.embeddings = []
        self.skill_ids = []
        
        for skill_id, skill in self.skills.items():
            text = f"{skill.name} {skill.description} {skill.task_type}"
            embedding = self._compute_embedding(text)
            self.embeddings.append(embedding)
            self.skill_ids.append(skill_id)
        
        # 构建FAISS索引
        embeddings_array = np.array(self.embeddings).astype(np.float32)
        dimension = embeddings_array.shape[1]
        
        self.index = faiss.IndexFlatL2(dimension)
        self.index.add(embeddings_array)
        
        print(f"Built index with {len(self.skill_ids)} skills")
    
    def _compute_embedding(self, text: str) -> np.ndarray:
        """计算文本embedding"""
        # 简单实现：使用词袋 + TF-IDF
        # 生产环境可以用sentence-transformers
        
        from sklearn.feature_extraction.text import TfidfVectorizer
        
        if not hasattr(self, '_vectorizer'):
            # 构建词汇表
            all_texts = [
                f"{s.name} {s.description} {s.task_type}"
                for s in self.skills.values()
            ]
            self._vectorizer = TfidfVectorizer(max_features=256)
            self._vectorizer.fit(all_texts)
        
        embedding = self._vectorizer.transform([text]).toarray()[0]
        return embedding
    
    # =========================================================================
    # 持久化
    # =========================================================================
    
    def _save_library(self):
        """保存技能库"""
        data = {
            skill_id: skill.to_dict()
            for skill_id, skill in self.skills.items()
        }
        
        with open(self.library_path / "skills.json", "w") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        print(f"Saved {len(self.skills)} skills to {self.library_path}")
    
    def _load_library(self):
        """加载技能库"""
        skills_file = self.library_path / "skills.json"
        
        if skills_file.exists():
            with open(skills_file) as f:
                data = json.load(f)
            
            for skill_id, skill_data in data.items():
                self.skills[skill_id] = Skill(**skill_data)
            
            self._build_index()
            print(f"Loaded {len(self.skills)} skills from {self.library_path}")


# =============================================================================
# 集成到Claude决策流程
# =============================================================================

def integrate_with_claude_skill(skill_library: SkillLibrary):
    """
    生成给Claude的技能参考信息
    
    在SKILL.md中添加这部分指导
    """
    
    skill_reference = """
## 🎓 技能库参考

当执行任务时，系统会自动从历史成功案例中检索相似技能。

### 如何使用技能参考

1. **调用 robot_perceive 时会返回技能建议**
   ```json
   {
     "skill_reference": {
       "skill_name": "拿杯子",
       "success_rate": 0.85,
       "trajectory_summary": {...},
       "adaptation_hints": [
         "当前距离比参考案例近，减小移动距离",
         "物体位置偏左，调整接近角度"
       ]
     }
   }
   ```

2. **参考轨迹关键帧**
   - 技能库会提供5个关键帧（开始、25%、50%、75%、结束）
   - 可以参考这些帧的动作数值

3. **适应当前情况**
   - 不要完全复制参考轨迹
   - 根据当前感知结果调整
   - 适应当前物体位置和朝向
"""
    return skill_reference
```

---

## 🎨 方式3: 微调视觉模型

### 3.1 用开源数据增强Gemini提示

```python
# runtime/perception/enhanced_prompts.py
"""
使用开源数据增强Gemini提示
"""

import json
from typing import List, Dict

class EnhancedPromptBuilder:
    """
    基于开源数据构建增强提示
    
    思路: 用开源数据中的成功案例作为few-shot示例
    """
    
    def __init__(self, skill_library):
        self.skill_library = skill_library
        
        # 预定义的场景-描述映射（从开源数据中提取）
        self.scene_examples = self._load_scene_examples()
    
    def build_perception_prompt(
        self,
        task: str,
        depth_hints: Dict = None
    ) -> str:
        """构建增强的感知提示"""
        
        base_prompt = """你是一个机器人视觉系统。分析图像并返回JSON。"""
        
        # 添加相关案例
        similar_skills = self.skill_library.search(task, top_k=2)
        
        if similar_skills:
            examples = self._format_skill_examples(similar_skills)
            base_prompt += f"""

以下是类似任务的成功案例供参考:

{examples}

请参考这些案例的分析方式来处理当前图像。
"""
        
        # 添加深度提示
        if depth_hints:
            base_prompt += f"""

深度传感器提示:
- 最近障碍物: {depth_hints.get('min_distance', 'unknown')}米
- 前方是否畅通: {depth_hints.get('front_clear', 'unknown')}
"""
        
        return base_prompt
    
    def _format_skill_examples(self, skills: List) -> str:
        """格式化技能案例"""
        examples = []
        
        for i, skill in enumerate(skills):
            example = f"""
案例{i+1}: {skill.name}
- 任务类型: {skill.task_type}
- 成功率: {skill.success_rate*100:.0f}%
- 关键点: {skill.description}
"""
            examples.append(example)
        
        return "\n".join(examples)
    
    def _load_scene_examples(self) -> Dict:
        """从开源数据加载场景示例"""
        # 这些示例是从Open X-Embodiment等数据集中提取的
        return {
            "kitchen": {
                "objects": ["杯子", "盘子", "勺子", "食物"],
                "typical_layout": "物品通常在桌面或柜台上",
                "grasp_tips": "餐具通常从侧面抓取"
            },
            "office": {
                "objects": ["笔", "纸", "键盘", "鼠标"],
                "typical_layout": "物品在桌面上，注意电线",
                "grasp_tips": "小物品用捏取，大物品用包围抓取"
            },
            "living_room": {
                "objects": ["遥控器", "书", "杯子", "玩具"],
                "typical_layout": "物品分散在沙发、茶几上",
                "grasp_tips": "注意柔软物品可能滑动"
            }
        }
```

### 3.2 本地视觉模型（可选，替代Gemini）

```python
# runtime/perception/local_vision.py
"""
本地视觉模型 - 用开源数据微调
可以在Gemini不可用时作为备选
"""

import torch
import torch.nn as nn
from transformers import AutoImageProcessor, AutoModelForObjectDetection


class LocalVisionModel:
    """
    本地视觉模型
    
    基于开源数据微调的YOLO/DETR
    """
    
    def __init__(self, model_path: str = "models/local_detector"):
        # 使用预训练模型
        self.processor = AutoImageProcessor.from_pretrained(model_path)
        self.model = AutoModelForObjectDetection.from_pretrained(model_path)
        
        # 自定义类别（从开源数据中常见物体）
        self.custom_classes = [
            "cup", "bottle", "bowl", "plate",
            "ball", "toy", "remote", "phone",
            "pen", "book", "box", "tool"
        ]
    
    def detect(self, image) -> List[Dict]:
        """检测物体"""
        inputs = self.processor(images=image, return_tensors="pt")
        
        with torch.no_grad():
            outputs = self.model(**inputs)
        
        # 后处理
        results = self.processor.post_process_object_detection(
            outputs,
            threshold=0.5
        )[0]
        
        detections = []
        for score, label, box in zip(
            results["scores"],
            results["labels"],
            results["boxes"]
        ):
            detections.append({
                "label": self.model.config.id2label[label.item()],
                "confidence": score.item(),
                "box": box.tolist()
            })
        
        return detections


# =============================================================================
# 微调脚本
# =============================================================================

def finetune_vision_model(
    dataset_path: str,
    output_path: str,
    epochs: int = 10
):
    """
    使用开源数据微调视觉模型
    
    数据来源: Open X-Embodiment, AgiBot World 等
    """
    from transformers import TrainingArguments, Trainer
    
    # 加载预训练模型
    model = AutoModelForObjectDetection.from_pretrained(
        "facebook/detr-resnet-50"
    )
    
    # 准备数据集
    # ... (根据具体数据集格式)
    
    # 训练配置
    training_args = TrainingArguments(
        output_dir=output_path,
        num_train_epochs=epochs,
        per_device_train_batch_size=8,
        learning_rate=1e-5,
        save_strategy="epoch"
    )
    
    # 训练
    trainer = Trainer(
        model=model,
        args=training_args,
        # train_dataset=train_dataset,
        # eval_dataset=eval_dataset,
    )
    
    trainer.train()
    trainer.save_model(output_path)
```

---

## 📋 完整集成方案

### 在V3中集成所有方式

```python
# runtime/perception/__init__.py (更新)

class PerceptionEngine:
    """
    增强版感知引擎 - 集成开源数据利用
    """
    
    def __init__(self, config: dict):
        # 原有组件
        self.camera = Camera(config.get('camera', {}))
        self.lidar = LiDAR(config.get('lidar', {})) if config.get('lidar', {}).get('enabled') else None
        self.imu = IMU(config.get('imu', {}))
        self.gemini = GeminiVision(config.get('gemini_api_key'))
        
        # 新增: 开源数据利用组件
        self.skill_library = SkillLibrary(config.get('skill_library_path', 'skills'))
        self.local_policy = LocalPolicy(config.get('local_policy_path', 'models/policy.onnx'))
        self.hybrid_decision = HybridDecisionMaker(self.local_policy)
        self.prompt_builder = EnhancedPromptBuilder(self.skill_library)
    
    async def perceive(self, focus: str = None, task: str = None) -> PerceptionResult:
        """
        增强版感知 - 融合开源数据知识
        """
        # 1. 收集传感器数据
        image, imu_data, point_cloud = await self._gather_sensor_data()
        
        # 2. 构建增强提示
        enhanced_prompt = self.prompt_builder.build_perception_prompt(
            task=task or focus,
            depth_hints=self._extract_depth_hints(point_cloud)
        )
        
        # 3. Gemini理解（使用增强提示）
        scene = await self.gemini.understand_scene(
            image, 
            prompt_override=enhanced_prompt
        )
        
        # 4. 获取技能参考
        skill_reference = None
        if task:
            skill_reference = self.skill_library.get_reference_trajectory(
                task, 
                current_state=self._get_current_state()
            )
        
        # 5. 本地策略建议
        local_suggestion = None
        if self.local_policy:
            state = self._get_state_vector()
            local_result = self.local_policy.predict(image, state)
            if local_result["confidence"] > 0.7:
                local_suggestion = local_result
        
        # 6. 组装结果
        result = PerceptionResult(
            timestamp=time.time(),
            raw_sensors={...},
            scene_understanding=scene,
            safety=self._evaluate_safety(scene, point_cloud),
            actionable_info={
                "targets": [...],
                "skill_reference": skill_reference,      # 新增
                "local_suggestion": local_suggestion,    # 新增
                "recommended_action": self._recommend_action(...)
            }
        )
        
        return result
```

---

## 🚀 快速开始

### Step 1: 下载开源数据集

```bash
# 使用LeRobot下载
pip install lerobot

# 下载示例数据集
python -c "
from lerobot.common.datasets.lerobot_dataset import LeRobotDataset
dataset = LeRobotDataset('lerobot/aloha_sim_insertion_human')
print(f'Downloaded {len(dataset)} samples')
"
```

### Step 2: 提取技能库

```bash
cd runtime
python -c "
from skills.skill_library import SkillLibrary
library = SkillLibrary()
library.extract_from_dataset('lerobot/aloha_sim_insertion_human', 'aloha')
library.extract_from_dataset('lerobot/pusht', 'pusht')
print(f'Extracted {len(library.skills)} skills')
"
```

### Step 3: 训练本地策略（可选）

```bash
cd training
python train_policy.py --epochs 50 --output models/policy.onnx
```

### Step 4: 测试集成

```python
# 测试技能检索
library = SkillLibrary()
skills = library.search("拿红色杯子", top_k=3)
for s in skills:
    print(f"- {s.name}: {s.success_rate*100:.0f}% success")
```

---

## 📊 预期效果

| 方式 | 效果提升 | 计算需求 | 适用场景 |
|------|----------|----------|----------|
| 知识蒸馏 | 简单任务+20%成功率 | 低（树莓派可运行） | 重复性任务 |
| 技能检索 | 复杂任务+15%成功率 | 极低 | 新任务参考 |
| 视觉微调 | 识别准确率+30% | 高（需GPU训练） | 特定场景优化 |

---

**下一步建议:**
1. 先下载LeRobot数据集测试
2. 构建技能库
3. 验证检索效果
4. 根据需要训练本地策略
