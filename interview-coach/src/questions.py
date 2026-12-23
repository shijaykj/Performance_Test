"""Senior-level question bank. 15 per topic. No double quotes, backslashes or ' :: '."""
JMETER = [
"How would you design a JMeter test that sustains 5,000 requests per second, and how do you prove the load generators are not the bottleneck?",
"Explain closed versus open workload models. How do Concurrency Thread Group, Open Model Thread Group and Throughput Shaping Timer relate to each?",
"What is coordinated omission, how can it distort JMeter percentiles, and how would you reduce its effect?",
"A script passes with 1 user but fails with 200. Walk through how you find the cause, covering correlation, test data and session handling.",
"How do you choose between Regular Expression, JSON JMESPath and Boundary Extractors at high load, and what is the cost of each?",
"Describe distributed JMeter testing. What are its limits, and when would you use independent containers or injectors instead?",
"How do you size JMeter heap, choose garbage collector settings and pick listeners for a 4 hour endurance test?",
"Explain JMeter element execution order and scoping. Give an example where a wrongly scoped timer or assertion ruined a test.",
"How would you run JMeter in a CI/CD pipeline with pass or fail gates that are not flaky?",
"When do you use JSR223 with Groovy, and which caching and variable mistakes hurt its performance?",
"How do you model realistic pacing, think time and arrival rates from production logs in JMeter?",
"How would you load test an OAuth2 protected API where tokens expire every 5 minutes across 2,000 virtual users?",
"How do you test Kafka, JMS or WebSocket workloads with JMeter, and how do you measure end to end latency correctly?",
"JMeter reports a 900 ms average while the APM tool reports 200 ms for the same transaction. How do you explain and prove the gap?",
"How do you parameterise data for multiple threads and injectors so that no two users ever share a record?",
]
JAVA = [
"Compare G1, ZGC and Parallel GC. How would you choose one for a low latency service with a 16 GB heap?",
"CPU is at 95 percent on a production JVM. Walk through your diagnosis step by step, including the tools and what you look for.",
"How do you find a memory leak from a heap dump? Explain shallow size, retained size and dominator trees.",
"How does ConcurrentHashMap work in modern Java, and when can it still become a contention point?",
"Explain the Java Memory Model, happens-before and volatile, using a real bug that they prevent.",
"How would you size a thread pool for an IO heavy service, and what goes wrong with an unbounded queue?",
"What do virtual threads change for throughput, and in which cases do they not help or even hurt?",
"How do you read a thread dump to tell apart a deadlock, lock contention and connection pool exhaustion?",
"Explain JIT compilation, warm-up, inlining and deoptimisation. How do they affect the way you run performance tests?",
"Why are naive microbenchmarks misleading, and how does JMH deal with those problems?",
"A service has long GC pauses only at peak load. Which GC log evidence do you collect and what do you try first?",
"How would you detect and fix a native memory or Metaspace leak when heap usage looks healthy?",
"Compare synchronized, ReentrantLock, StampedLock and atomic classes under low and high contention.",
"How does HikariCP pool size affect latency and throughput, and how would you find the right value?",
"How would you design timeouts, retries and circuit breakers in Java so that a slow dependency does not cause a cascading failure?",
]
SQL = [
"A query was fast yesterday and slow today with no code change. How do you investigate?",
"Explain nested loop, hash and merge joins. When does the optimiser choose each one, and when is it wrong?",
"How do you design a composite index? Explain column order, selectivity, covering indexes and the cost on writes.",
"What is parameter sniffing or a bad bind variable plan, and how do you fix it safely in production?",
"Compare the isolation levels, including snapshot or MVCC behaviour. Which anomalies does each one allow?",
"How do you diagnose and resolve deadlocks in a high concurrency OLTP system?",
"Write or describe a query that finds the 95th percentile response time per transaction per hour, and explain how you would tune it.",
"How do window functions such as ROW_NUMBER, RANK and LAG differ, and how can they replace slow self joins?",
"Why does OFFSET pagination slow down on deep pages, and how does keyset pagination solve it?",
"What makes a predicate non-sargable? Give three examples and rewrite each one so that an index can be used.",
"How do stale statistics and data skew mislead the optimiser, and what do you do about it?",
"When would you partition a table, and in which cases does partitioning make performance worse?",
"How do you find the top SQL statements to tune during a load test, and which metrics do you rank them by?",
"What is the N plus 1 query problem, how do you spot it in a load test, and how do you fix it?",
"How do you build a test database whose performance is representative of production without exposing personal data?",
]
PERF = [
"How do you derive non-functional requirements and a workload model when the business gives you no numbers?",
"Explain Little's Law and use it to check whether a load test with 500 users, 10 seconds of think time and 2 second responses is valid.",
"Throughput plateaus while response time climbs and CPU stays at 40 percent. What are your hypotheses and how do you test each one?",
"Why are averages misleading? Explain how you use percentiles, histograms and error budgets when reporting results.",
"How would you use the Universal Scalability Law or a similar model for capacity planning?",
"Design a performance testing strategy for a microservices platform with 60 services and weekly releases.",
"How do you tune Kubernetes requests, limits and autoscaling for a latency sensitive service, and how does CPU throttling show up?",
"Describe the difference between load, stress, spike, soak and breakpoint tests, and the risk that each one targets.",
"A release is 15 percent slower at the 95th percentile. How do you decide whether it is noise, and do you block the release?",
"How do you combine metrics, traces, logs and profiles to locate a bottleneck across several services?",
"How would you test and tune a caching layer, including hit ratio, stampedes and cold start behaviour?",
"How do you run performance tests safely in production, and which guardrails do you put in place?",
"Your performance environment is one quarter the size of production. How do you make defensible predictions?",
"Describe the hardest performance problem you solved. What was the evidence, the root cause, the fix and the measured result?",
"How do you explain a serious performance risk to senior stakeholders two days before go-live?",
]
TOPICS = ["JMeter", "Java", "SQL", "Performance Engineering"]
# Interleaved, so consecutive positions rotate through the four topics.
BANK = [f"{t} :: {q}" for row in zip(JMETER, JAVA, SQL, PERF) for t, q in zip(TOPICS, row)]
assert len(BANK) == 60 and len(set(BANK)) == 60
assert not any(c in b for b in BANK for c in '"\\\n')
