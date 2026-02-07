"""
Seed 1000 questions into the database.
Topics: Data structures, LLM, Operating systems, Math, and more.
Each question has 2-4 options. LLM-ready schema for future runtime generation.
Run: python -m scripts.seed_questions
"""
import asyncio
import hashlib
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import select

from app.core.database import async_engine, AsyncSessionLocal
from app.models.db_models import Base, Question, QuestionSourceEnum


def _hash_answer(answer: str) -> str:
    return hashlib.sha256(answer.strip().lower().encode()).hexdigest()


def _make_choices(correct: str, wrong: list[str], num_options: int = None) -> list[str]:
    """Create choices with 2-4 options. correct and wrong must not overlap."""
    wrong = [w for w in wrong if w != correct]
    wrong = list(dict.fromkeys(wrong))
    n = num_options or random.randint(2, 4)
    n = min(n, len(wrong) + 1)
    picks = random.sample(wrong, min(n - 1, len(wrong)))
    choices = [correct] + picks
    random.shuffle(choices)
    return choices


# --- Data Structures ---
DATA_STRUCTURE_QUESTIONS = [
    (1, "What is a LIFO data structure?", "Stack", ["Queue", "Array", "Linked List"]),
    (1, "Which data structure uses FIFO?", "Queue", ["Stack", "Hash Table", "Tree"]),
    (1, "What is the main operation of a stack?", "Push and Pop", ["Enqueue and Dequeue"]),
    (1, "Array elements are stored in ________ memory.", "Contiguous", ["Random", "Scattered", "Linked"]),
    (1, "A linked list node contains:", "Data and pointer", ["Only data", "Only pointer"]),
    (2, "What is the time complexity of binary search?", "O(log n)", ["O(n)", "O(n^2)", "O(1)"]),
    (2, "Which is NOT a linear data structure?", "Tree", ["Array", "Linked List", "Queue"]),
    (2, "In a BST, left child is ________ than parent.", "Smaller", ["Greater", "Equal"]),
    (2, "Which sorting has O(n log n) average case?", "Merge Sort", ["Bubble Sort", "Insertion Sort"]),
    (2, "Hash table collision handling: open addressing uses ________.", "Probing", ["Chaining", "Rehashing"]),
    (3, "What is the height of a binary tree with n nodes (worst case)?", "n-1", ["log n", "n/2", "2^n"]),
    (3, "Dijkstra's algorithm finds:", "Shortest path", ["Longest path", "Cycle detection"]),
    (3, "Heap is typically used to implement:", "Priority Queue", ["Stack", "Queue"]),
    (3, "BFS uses which data structure?", "Queue", ["Stack", "Array"]),
    (3, "In AVL tree, balance factor is in range:", "[-1, 1]", ["[0, 2]", "[-2, 2]"]),
    (4, "Red-Black tree ensures O(log n) for:", "Insert, delete, search", ["Only search", "Only insert"]),
    (4, "Trie is optimized for:", "Prefix matching", ["Sorting", "Hashing"]),
    (4, "Union-Find supports which operation?", "Find and Union", ["Only Find", "Only Union"]),
    (4, "Segment tree supports _________ queries.", "Range", ["Point", "Single"]),
    (4, "B-tree is used in:", "Databases", ["Web servers", "Caches"]),
    (5, "What is the amortized cost of dynamic array append?", "O(1)", ["O(log n)", "O(n)"]),
    (5, "Suffix tree for string of length n has __________ nodes.", "O(n)", ["O(n^2)", "O(n log n)"]),
    (5, "Bloom filter can have:", "False positives", ["False negatives only", "Neither"]),
    (5, "Skip list has expected search time:", "O(log n)", ["O(n)", "O(1)"]),
    (5, "AA tree is a variant of:", "Red-Black tree", ["B-tree", "AVL tree"]),
]

# --- LLM / AI ---
LLM_QUESTIONS = [
    (1, "What does LLM stand for?", "Large Language Model", ["Long Learning Machine", "Layered Logic Model"]),
    (1, "Transformer architecture was introduced by:", "Google (Attention is All You Need)", ["OpenAI", "Meta"]),
    (1, "GPT stands for:", "Generative Pre-trained Transformer", ["General Purpose Technology", "Global Processing Tool"]),
    (1, "What is a token in NLP?", "A unit of text (word/subword)", ["A password", "A variable"]),
    (1, "Fine-tuning adapts a model for:", "Specific tasks", ["General tasks only"]),
    (2, "What is attention mechanism?", "Weighing importance of input parts", ["Looking at screen", "Memory allocation"]),
    (2, "BERT is primarily used for:", "Understanding (encoder)", ["Generation (decoder)", "Both"]),
    (2, "What is prompt engineering?", "Crafting input to get desired output", ["Training models", "Debugging code"]),
    (2, "RLHF stands for:", "Reinforcement Learning from Human Feedback", ["Random Learning from Human Factor"]),
    (2, "Hallucination in LLMs means:", "Generating false or nonsensical content", ["Forgetting context"]),
    (3, "What is the context window?", "Max input tokens a model can process", ["Screen size", "Memory limit"]),
    (3, "LoRA reduces fine-tuning by:", "Training low-rank adapters", ["Training full model"]),
    (3, "Temperature in sampling controls:", "Randomness", ["Speed", "Memory"]),
    (3, "Few-shot learning uses:", "Few examples in prompt", ["Few parameters", "Few layers"]),
    (3, "Embedding represents text as:", "Dense vector", ["Sparse matrix", "String"]),
    (4, "KV cache speeds up:", "Autoregressive generation", ["Training", "Embedding"]),
    (4, "Mixture of Experts (MoE) uses:", "Sparse activation", ["Dense activation"]),
    (4, "Retrieval-Augmented Generation (RAG) combines:", "LLM + external knowledge", ["Multiple LLMs only"]),
    (4, "What is chain-of-thought prompting?", "Step-by-step reasoning in prompt", ["Short prompts only"]),
    (4, "Quantization reduces model:", "Precision (e.g., FP32→INT8)", ["Layers", "Parameters count"]),
    (5, "Flash Attention improves:", "Memory efficiency and speed", ["Accuracy only"]),
    (5, "SFT in LLM training means:", "Supervised Fine-Tuning", ["Stochastic Full Training"]),
    (5, "PEFT stands for:", "Parameter-Efficient Fine-Tuning", ["Perfect Efficient Full Tuning"]),
    (5, "Speculative decoding uses:", "Draft model + verification", ["Single model only"]),
    (5, "DPO (Direct Preference Optimization) replaces:", "RLHF's reward model", ["Pre-training"]),
]

# --- Operating Systems ---
OS_QUESTIONS = [
    (1, "What does CPU stand for?", "Central Processing Unit", ["Computer Processing Unit", "Core Processing Unit"]),
    (1, "OS manages:", "Hardware resources", ["Only software", "Only users"]),
    (1, "RAM stands for:", "Random Access Memory", ["Read Access Memory", "Run All Memory"]),
    (1, "A process is:", "Program in execution", ["A file", "A folder"]),
    (1, "Kernel is the ________ of OS.", "Core", ["Shell", "Interface"]),
    (2, "Context switch happens when:", "CPU switches process", ["User logs in", "File is saved"]),
    (2, "Virtual memory uses:", "Disk as extension of RAM", ["Only RAM", "Only disk"]),
    (2, "Deadlock involves:", "Mutual exclusion and hold-wait", ["Only one process"]),
    (2, "Scheduling: FCFS stands for:", "First-Come First-Served", ["Fast CPU First Serve"]),
    (2, "A thread shares _________ with process.", "Address space", ["Nothing", "Only stack"]),
    (3, "Banker's algorithm prevents:", "Deadlock", ["Starvation", "Thrashing"]),
    (3, "Page fault occurs when:", "Page not in memory", ["Page corrupted", "Page locked"]),
    (3, "LRU stands for:", "Least Recently Used", ["Least Resource Used", "Last Read Unit"]),
    (3, "Inode stores:", "File metadata", ["File content", "File name only"]),
    (3, "Semaphore is used for:", "Synchronization", ["Scheduling", "Memory management"]),
    (4, "Copy-on-Write optimizes by:", "Delaying copy until write", ["Never copying", "Always copying"]),
    (4, "What is a race condition?", "Result depends on execution order", ["Slow execution", "Wrong algorithm"]),
    (4, "MMU stands for:", "Memory Management Unit", ["Main Memory Unit"]),
    (4, "Real-time OS must guarantee:", "Bounded response time", ["Fast boot", "Low memory"]),
    (4, "Monolithic kernel has all in:", "Single address space", ["User space", "Separate modules"]),
    (5, "Microkernel keeps only _____ in kernel.", "Minimal (scheduling, IPC)", ["Everything", "Nothing"]),
    (5, "Belady's anomaly occurs in:", "FIFO page replacement", ["LRU", "Optimal"]),
    (5, "IPC stands for:", "Inter-Process Communication", ["Internet Protocol Control"]),
    (5, "Priority inversion occurs when:", "Low-priority holds lock needed by high", ["High priority runs first"]),
    (5, "RAID 1 provides:", "Mirroring", ["Striping only", "Parity only"]),
]

# --- Mathematics (subset) ---
MATH_QUESTIONS = [
    (1, "What is 2 + 3?", "5", ["4", "6", "7"]),
    (1, "What is 10 - 4?", "6", ["5", "7", "8"]),
    (1, "What is 3 × 4?", "12", ["7", "10", "14"]),
    (1, "What is 8 ÷ 2?", "4", ["2", "6", "3"]),
    (1, "What is 5 + 7?", "12", ["11", "13", "14"]),
    (2, "What is 15 × 2?", "30", ["25", "35", "28"]),
    (2, "What is 100 ÷ 5?", "20", ["15", "25", "22"]),
    (2, "What is 12 + 18?", "30", ["28", "32", "29"]),
    (2, "What is 7 × 6?", "42", ["40", "44", "48"]),
    (2, "What is 36 ÷ 4?", "9", ["8", "10", "6"]),
    (3, "What is 2^5?", "32", ["16", "64", "10"]),
    (3, "Square root of 64?", "8", ["6", "7", "9"]),
    (3, "What is 15% of 200?", "30", ["25", "35", "20"]),
    (3, "What is 3^3?", "27", ["9", "81", "12"]),
    (3, "What is 144 ÷ 12?", "12", ["10", "14", "11"]),
    (4, "What is log₂(8)?", "3", ["2", "4", "1"]),
    (4, "What is (2+3)²?", "25", ["10", "13", "20"]),
    (4, "What is 5! (factorial)?", "120", ["24", "60", "100"]),
    (4, "What is 2^10?", "1024", ["512", "256", "2048"]),
    (4, "What is √144?", "12", ["11", "13", "14"]),
    (5, "What is 7! / 5!?", "42", ["35", "120", "2"]),
    (5, "What is ∑(i=1 to 5) i?", "15", ["10", "20", "12"]),
    (5, "What is 2^8?", "256", ["128", "512", "64"]),
    (5, "What is 1000 mod 7?", "6", ["5", "4", "3"]),
    (5, "What is LCM(12, 18)?", "36", ["6", "72", "24"]),
]

# --- Programming / General CS ---
PROGRAMMING_QUESTIONS = [
    (1, "What does API stand for?", "Application Programming Interface", ["Advanced Program Interface", "Auto Program Input"]),
    (1, "HTTP stands for:", "HyperText Transfer Protocol", ["High Transfer Protocol", "Hyper Transfer"]),
    (1, "Compiled language example:", "C", ["Python", "JavaScript"]),
    (1, "What is a variable?", "Named storage for data", ["A function", "A loop"]),
    (1, "Boolean has _______ values.", "Two (true/false)", ["One", "Many"]),
    (2, "Recursion is when a function:", "Calls itself", ["Calls another", "Returns void"]),
    (2, "OOP encapsulates:", "Data and methods", ["Only data", "Only methods"]),
    (2, "Git is a:", "Version control system", ["Programming language", "Database"]),
    (2, "REST uses HTTP methods:", "GET, POST, PUT, DELETE", ["Only GET", "Only POST"]),
    (2, "SQL stands for:", "Structured Query Language", ["Simple Query Logic"]),
    (3, "Docker provides:", "Containerization", ["Virtualization only", "Compilation"]),
    (3, "Event loop is used in:", "Async programming", ["Sync only", "Compilation"]),
    (3, "Database ACID ensures:", "Transaction reliability", ["Speed only", "Size only"]),
    (3, "Load balancer distributes:", "Traffic across servers", ["Code across teams"]),
    (3, "CI/CD automates:", "Build, test, deploy", ["Only build", "Only test"]),
    (4, "CAP theorem: you cannot have:", "Consistency, Availability, Partition tolerance all", ["Any two", "Only one"]),
    (4, "gRPC uses:", "Protocol Buffers", ["JSON only", "XML only"]),
    (4, "Kubernetes orchestrates:", "Containers", ["VMs only", "Bare metal"]),
    (4, "Circuit breaker prevents:", "Cascade failures", ["All failures", "Slow responses"]),
    (4, "Idempotent API means:", "Same result for repeated calls", ["Faster on repeat", "Different each time"]),
    (5, "Eventual consistency means:", "Consistent after some time", ["Never consistent", "Always consistent"]),
    (5, "CQRS separates:", "Read and write models", ["APIs", "Databases"]),
    (5, "Sidecar pattern in microservices:", "Helper container alongside main", ["Main container only"]),
    (5, "Saga pattern handles:", "Distributed transactions", ["Single DB transactions"]),
    (5, "Bloom filter guarantees:", "No false negatives", ["No false positives", "Both"]),
]

# --- Networking ---
NETWORKING_QUESTIONS = [
    (1, "IP stands for:", "Internet Protocol", ["Internal Protocol", "Input Port"]),
    (1, "TCP ensures:", "Reliable delivery", ["Fast only", "No ordering"]),
    (1, "DNS converts:", "Domain to IP", ["IP to domain only", "Domain to port"]),
    (1, "Port 80 is for:", "HTTP", ["HTTPS", "SSH"]),
    (1, "HTTP is _________ protocol.", "Stateless", ["Stateful", "Connectionless"]),
    (2, "TCP handshake has _____ steps.", "3", ["2", "4", "5"]),
    (2, "UDP is _________ than TCP.", "Faster but unreliable", ["Slower", "More reliable"]),
    (2, "HTTPS adds _________ to HTTP.", "Encryption (TLS)", ["Compression", "Caching"]),
    (2, "Subnet mask divides:", "Network and host parts", ["Only hosts", "Only networks"]),
    (2, "Latency is:", "Round-trip time", ["Bandwidth", "Packet size"]),
    (3, "CDN caches content:", "Near users", ["Only at origin", "In one place"]),
    (3, "Load balancer algorithms include:", "Round-robin, least connections", ["Random only"]),
    (3, "MTU stands for:", "Maximum Transmission Unit", ["Minimum Transfer Unit"]),
    (3, "NAT allows:", "Private IPs to access internet", ["Public IPs only", "No routing"]),
    (3, "BGP is used for:", "Inter-domain routing", ["Local routing", "DNS"]),
    (4, "QUIC is built on:", "UDP", ["TCP", "HTTP"]),
    (4, "TCP congestion control uses:", "Slow start, AIMD", ["Fixed window", "No control"]),
    (4, "OSI model has _____ layers.", "7", ["5", "4", "9"]),
    (4, "TLS handshake negotiates:", "Cipher suite", ["Only certificate", "Only key"]),
    (4, "Anycast routes to:", "Nearest of many", ["Farthest", "Random"]),
    (5, "HTTP/2 uses:", "Multiplexing", ["Single connection per request"]),
    (5, "mTLS provides:", "Mutual authentication", ["Server auth only", "No auth"]),
    (5, "Jitter is variation in:", "Latency", ["Bandwidth", "Packet loss"]),
    (5, "Rate limiting protects against:", "DDoS", ["Slow queries only", "Bugs"]),
    (5, "Zero Trust means:", "Verify every request", ["Trust internal only", "No auth"]),
]

# --- Databases ---
DB_QUESTIONS = [
    (1, "SQL is used for:", "Relational databases", ["NoSQL only", "File systems"]),
    (1, "Primary key?", "Unique identifier for row", ["Optional", "Multiple per table"]),
    (1, "SELECT retrieves:", "Data", ["Schema", "Indexes"]),
    (1, "WHERE clause filters:", "Rows", ["Columns", "Tables"]),
    (1, "INSERT adds:", "New rows", ["Columns", "Tables"]),
    (2, "JOIN combines:", "Tables", ["Databases", "Servers"]),
    (2, "Index speeds up:", "Lookups", ["Inserts only", "Deletes"]),
    (2, "ACID stands for:", "Atomicity, Consistency, Isolation, Durability", ["Different terms"]),
    (2, "NoSQL includes:", "Document, key-value, graph", ["Only relational"]),
    (2, "Normalization reduces:", "Redundancy", ["Speed", "Size"]),
    (3, "Transaction isolation levels:", "Read uncommitted to Serializable", ["Only one level"]),
    (3, "Sharding splits data by:", "Key/range", ["Time only", "Random"]),
    (3, "CAP: CP system sacrifices:", "Availability", ["Consistency", "Partition tolerance"]),
    (3, "Write-ahead log ensures:", "Durability", ["Speed", "Consistency only"]),
    (3, "Connection pool:", "Reuses DB connections", ["Creates new each time"]),
    (4, "Eventual consistency in DB:", "Replicas converge over time", ["Never consistent", "Always sync"]),
    (4, "CQRS separates:", "Read and write", ["Tables", "Databases"]),
    (4, "Materialized view:", "Pre-computed query result", ["Virtual only", "Temporary"]),
    (4, "Two-phase commit (2PC):", "Distributed transaction protocol", ["Single node only"]),
    (4, "CRDT allows:", "Conflict-free distributed updates", ["Only single node"]),
    (5, "Clock-SI provides:", "Distributed snapshot isolation", ["Only local SI"]),
    (5, "Saga compensates with:", "Compensating transactions", ["Rollback only", "No compensation"]),
    (5, "LSM tree optimizes:", "Writes", ["Reads only", "Neither"]),
    (5, "Vector DB is for:", "Similarity search", ["Exact match only", "Text only"]),
    (5, "Paxos achieves:", "Distributed consensus", ["Only replication", "Only sharding"]),
]


def _collect_all() -> list[tuple[int, str, str, list[str]]]:
    """Collect all questions from all topics."""
    all_q = []
    for lst in [
        DATA_STRUCTURE_QUESTIONS,
        LLM_QUESTIONS,
        OS_QUESTIONS,
        MATH_QUESTIONS,
        PROGRAMMING_QUESTIONS,
        NETWORKING_QUESTIONS,
        DB_QUESTIONS,
    ]:
        all_q.extend(lst)
    return all_q


def _generate_questions() -> list[dict]:
    """Generate 1000 questions: mix of topics, 2-4 options each."""
    random.seed(42)
    pool = _collect_all()

    # Group by difficulty
    by_diff: dict[int, list] = {1: [], 2: [], 3: [], 4: [], 5: []}
    for d, p, c, w in pool:
        by_diff[d].append((p, c, w))

    questions = []
    target_per_diff = 200

    for diff in range(1, 6):
        avail = by_diff[diff]
        needed = target_per_diff
        idx = 0
        while needed > 0 and avail:
            p, c, w = avail[idx % len(avail)]
            num_opts = random.randint(2, 4)
            choices = _make_choices(c, w, num_opts)
            questions.append({
                "difficulty": diff,
                "prompt": p,
                "choices": choices,
                "correct": c,
            })
            needed -= 1
            idx += 1

        # Pad with random from other difficulties if needed
        while needed > 0:
            other = random.choice(pool)
            d, p, c, w = other
            num_opts = random.randint(2, 4)
            choices = _make_choices(c, w, num_opts)
            questions.append({
                "difficulty": diff,
                "prompt": p,
                "choices": choices,
                "correct": c,
            })
            needed -= 1

    random.shuffle(questions)
    return questions[:1000]


async def seed():
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    questions_data = _generate_questions()
    print(f"Generated {len(questions_data)} questions (Data structures, LLM, OS, Math, Programming, Networking, DB)")

    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Question).limit(1))
        existing = result.scalar_one_or_none()
        if existing:
            print("Questions already exist. Skipping seed.")
            return

        for q in questions_data:
            question = Question(
                difficulty=q["difficulty"],
                prompt=q["prompt"],
                choices=q["choices"],
                correct_answer_hash=_hash_answer(q["correct"]),
                source=QuestionSourceEnum.SEEDED,
                tags=None,
            )
            session.add(question)
        await session.commit()
        print(f"Seeded {len(questions_data)} questions.")


if __name__ == "__main__":
    asyncio.run(seed())
