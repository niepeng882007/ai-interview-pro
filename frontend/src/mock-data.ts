import type { InterviewState } from "./types";

export const MOCK_STATE: InterviewState = {
  currentStage: "stage_b",
  turnCount: 8,
  stageTurnCount: 3,
  entryProject: "分布式缓存平台",
  focusArea: "架构设计",
  topicsCovered: {
    stage_a: {
      "Redis缓存策略": ["淘汰策略", "TTL管理"],
      "多级缓存架构": ["本地缓存", "一致性方案"],
      "Kafka消息可靠性": ["ack机制"],
    },
    stage_b: {
      "高并发场景": ["流量突增应对"],
      "缓存雪崩": ["预防机制"],
    },
  },
  stageSummaries: [
    {
      stage: "stage_a",
      summaryText:
        "候选人对分布式缓存平台架构有扎实理解，能清晰描述多级缓存的设计决策和技术权衡。对 Redis 集群模式和淘汰策略有深入实践经验。",
      keyFindings: [
        "对 Redis Cluster 的 slot 分配和故障转移机制理解深入",
        "多级缓存一致性方案设计合理，但缺少对极端场景的考虑",
        "Kafka 消息可靠性保障有实战经验，ack 机制配置得当",
      ],
      topicsAssessed: ["Redis缓存策略", "多级缓存架构", "Kafka消息可靠性"],
    },
  ],
  messages: [
    {
      role: "interviewer",
      content:
        "你好，我看了你的简历。你参与了分布式缓存平台的核心开发，能详细说说你在多级缓存架构设计中具体做了什么吗？",
      stage: "stage_a",
      turnNumber: 1,
    },
    {
      role: "candidate",
      content:
        "好的。我们的多级缓存架构分为三层：L1 是应用内存本地缓存（Caffeine），L2 是 Redis Cluster，L3 是数据库。我负责设计了缓存穿透、击穿和雪崩的防护策略，以及多级缓存之间的一致性方案。",
      stage: "stage_a",
      turnNumber: 1,
    },
    {
      role: "interviewer",
      content:
        "一致性方案具体怎么做的？L1 和 L2 之间的数据不一致你们怎么处理？有没有出过线上事故？",
      stage: "stage_a",
      turnNumber: 2,
      isFollowUp: true,
    },
    {
      role: "candidate",
      content:
        "我们采用的是「订阅失效」模式。当 L2 缓存更新时，通过 Redis Pub/Sub 广播失效消息，各节点收到后清除本地 L1 缓存。确实出过一次事故——在网络分区时，部分节点没收到失效通知，导致脏数据存活了约 30 秒。后来我们加了 L1 的硬性 TTL 上限兜底。",
      stage: "stage_a",
      turnNumber: 2,
    },
    {
      role: "interviewer",
      content: "Redis Cluster 的 slot 迁移过程中，你们的缓存平台是怎么保证服务不中断的？",
      stage: "stage_a",
      turnNumber: 3,
    },
    {
      role: "candidate",
      content:
        "Slot 迁移时，我们在客户端做了 ASK/MOVED 重定向的自动处理。同时在迁移前会预热目标节点的热 key，减少迁移期间的 cache miss。关键是我们用了 JedisCluster 的连接池，它能自动跟随 slot 映射变更。",
      stage: "stage_a",
      turnNumber: 3,
    },
    {
      role: "interviewer",
      content:
        "好，现在假设一个场景：周五晚高峰，你们的缓存平台突然收到 10 倍于平常的流量。Redis 集群的 CPU 已经到了 80%，部分请求开始超时。你作为核心开发，第一时间会怎么做？",
      stage: "stage_b",
      turnNumber: 4,
    },
    {
      role: "candidate",
      content:
        "首先我会确认是全局流量增长还是热 key 问题。查看监控判断是 QPS 均匀增长还是某些 key 的访问量激增。如果是热 key，优先启用本地缓存兜底，减轻 Redis 压力。同时联系运维评估是否需要紧急扩容。",
      stage: "stage_b",
      turnNumber: 4,
    },
    {
      role: "interviewer",
      content:
        "排查发现是某个促销活动导致的热 key 问题，单个商品详情 key 的 QPS 达到了 50 万。你的本地缓存方案能扛住吗？如果本地缓存也不够呢？",
      stage: "stage_b",
      turnNumber: 5,
      isFollowUp: true,
    },
  ],
  helpResponse: null,
  finalEvaluation: null,
  pendingTransition: null,
  lastOrchestratorEval: null,
};

export const MOCK_HELP_RESPONSE = {
  perfectAnswer:
    "面对单 key QPS 50 万的极端热 key 场景，本地缓存是第一道防线，但确实可能不够。我会采用多层应对策略：\n\n1. **本地缓存 + 随机抖动 TTL**：Caffeine 本地缓存可以承接大量读请求，但需要控制缓存大小避免 GC 压力\n2. **Redis 读写分离 + 多副本**：将热 key 复制到多个 slave 节点，读请求分散\n3. **热 key 探测 + 自动拆分**：将 `product:123` 拆分为 `product:123:1~N`，客户端随机选择副本读取\n4. **终极方案——前置 CDN 或边缘缓存**：对于商品详情这类读多写少的数据，可以推到 CDN 层缓存",
  analysis:
    "面试官在测试你处理极端场景的工程深度。关键不是给出一个「正确答案」，而是展示你的**分层思维**和**权衡取舍能力**。面试官想看到你能从本地缓存、Redis 架构、应用层拆分到基础设施层逐层升级方案，而不是只停留在单一层面。",
  keyPoints: [
    "展示分层思维：从 L1 本地缓存到 Redis 多副本到 CDN，逐层递进",
    "强调工程权衡：每个方案的适用场景和代价",
    "提及监控和自动化：热 key 探测应该是自动化的，而非人工排查",
  ],
};

export const MOCK_FINAL_EVAL = {
  stageScores: [
    {
      stage: "stage_a" as const,
      technicalDepth: 8,
      communicationClarity: 7,
      logicalReasoning: 8,
      practicalExperience: 9,
      specificFeedback: "对 Redis 和缓存架构有扎实的实践经验，能清晰描述设计决策。建议在表达时更注意结构化。",
      topicsExamined: ["Redis缓存策略", "多级缓存架构", "Kafka消息可靠性"],
    },
    {
      stage: "stage_b" as const,
      technicalDepth: 7,
      communicationClarity: 8,
      logicalReasoning: 8,
      practicalExperience: 7,
      specificFeedback: "场景分析思路清晰，但对极端情况的应对方案略显单薄，需要更多分层思考。",
      topicsExamined: ["高并发场景", "缓存雪崩", "热key处理"],
    },
    {
      stage: "stage_c" as const,
      technicalDepth: 7,
      communicationClarity: 8,
      logicalReasoning: 7,
      practicalExperience: 8,
      specificFeedback: "技术反思有深度，对项目中的权衡决策有清晰认知。建议多讨论失败案例中的收获。",
      topicsExamined: ["架构决策反思", "技术债务管理", "团队协作"],
    },
  ],
  overallRating: 7.6,
  strengths: [
    "对分布式缓存架构有深入的实战经验，能详细描述技术细节",
    "问题排查思路清晰，有系统性的方法论",
    "对技术选型有独立思考和权衡能力",
  ],
  weaknesses: [
    "在极端场景下的应对方案考虑不够全面",
    "表达时偶尔缺乏结构化，关键信息需要追问才能补全",
    "对非核心技术栈（如消息队列高级特性）的深度有限",
  ],
  recommendation: "HIRE" as const,
  detailedFeedback:
    "候选人展现了扎实的分布式系统实践经验，尤其在缓存架构设计方面。在深挖验证阶段表现优异，能够清晰描述多级缓存的设计决策和一致性保障方案，并能回忆起具体的线上事故和解决过程。\n\n场景考察阶段表现良好，面对高并发突发场景能快速定位问题方向，但在方案的完整性和分层递进上还有提升空间。\n\n整体来看，该候选人具备高级后端工程师的核心能力，建议录用。入职后可在系统设计和架构评审方面给予更多历练机会。",
  suggestedFollowUpTopics: [
    "分布式一致性协议",
    "微服务治理",
    "性能调优方法论",
    "大规模数据迁移",
  ],
};
