# interviews/services/question_bank.py

import random

# Difficulty mapping: junior=1, mid=2, senior=3
SENIORITY_DIFFICULTY = {
    "junior": 1,
    "mid": 2,
    "senior": 3,
}

DEFAULT_QUESTIONS = {
    "Django Developer": {
        "junior": {
            "technical": [
                "What is Django and why would you use it over other Python frameworks?",
                "Explain the difference between a Django project and a Django app.",
                "What are Django models and how do they map to database tables?",
                "How does URL routing work in Django?",
                "What is the purpose of Django's settings.py file?",
            ],
            "behavioral": [
                "Tell me about a recent project you worked on. What was your role?",
                "Describe a time you had to learn a new technology quickly.",
            ],
            "system": [
                "Design a simple to-do list application with user authentication.",
            ],
        },
        "mid": {
            "technical": [
                "Explain how Django's ORM handles transactions and when you'd use select_related vs prefetch_related.",
                "How would you design a scalable API with DRF for real-time updates?",
                "Describe how you'd debug N+1 queries in a production app.",
                "What are Django signals and when should you avoid using them?",
                "How do you implement custom middleware in Django?",
            ],
            "behavioral": [
                "Tell me about a time you refactored a complex module without breaking production.",
                "Describe a situation where you had to balance delivery speed with code quality.",
            ],
            "system": [
                "Design an admin dashboard for dynamic analytics with role-based access control.",
            ],
        },
        "senior": {
            "technical": [
                "How would you architect a Django application to handle 10 million requests per day?",
                "Explain Django's database connection pooling and how you'd optimize it for high-concurrency.",
                "What strategies would you use for zero-downtime database migrations in production?",
                "How would you implement multi-tenancy in a Django application?",
                "Describe your approach to horizontally scaling a Django application with Celery workers.",
            ],
            "behavioral": [
                "Tell me about a time you mentored a junior developer through a complex technical challenge.",
                "Describe a situation where you had to make a critical architecture decision under uncertainty.",
            ],
            "system": [
                "Design a distributed task queue system with monitoring, retry logic, and dead-letter queues.",
            ],
        },
    },
    "Frontend Developer": {
        "junior": {
            "technical": [
                "What is the difference between HTML, CSS, and JavaScript?",
                "Explain what responsive design is and how you achieve it.",
                "What is the DOM and how do you manipulate it with JavaScript?",
                "What is the difference between let, const, and var in JavaScript?",
                "How do CSS Flexbox and Grid differ from each other?",
            ],
            "behavioral": [
                "Tell me about a website or UI you built that you're proud of.",
                "Describe a time you received feedback on your work and how you handled it.",
            ],
            "system": [
                "Design a simple landing page layout for a product.",
            ],
        },
        "mid": {
            "technical": [
                "Explain the difference between virtual DOM and real DOM in React.",
                "How would you optimize a large single-page application for performance?",
                "Describe how you'd implement state management using Redux or Context API.",
                "What are Web Components and when would you use them?",
                "How do you handle cross-browser compatibility issues?",
            ],
            "behavioral": [
                "Tell me about a time you improved the usability of a web application.",
                "Describe a situation where you had to collaborate closely with backend engineers.",
            ],
            "system": [
                "Design a responsive dashboard layout that adapts across mobile, tablet, and desktop.",
            ],
        },
        "senior": {
            "technical": [
                "How would you architect a micro-frontend system for a large organization?",
                "Explain your strategy for implementing server-side rendering with hydration in React/Next.js.",
                "How would you build a real-time collaborative editor like Google Docs?",
                "Describe your approach to implementing a comprehensive design system at scale.",
                "What strategies would you use to achieve sub-second page load times on a complex SPA?",
            ],
            "behavioral": [
                "Tell me about a time you led a frontend architecture overhaul across multiple teams.",
                "Describe how you've driven technical standards and best practices in an organization.",
            ],
            "system": [
                "Design a plugin-based frontend architecture that supports third-party extensions.",
            ],
        },
    },
    "Data Scientist": {
        "junior": {
            "technical": [
                "What is the difference between classification and regression?",
                "Explain what overfitting is and how you can prevent it.",
                "What is the purpose of train/test splits in machine learning?",
                "Describe the difference between mean, median, and mode.",
                "What is a confusion matrix and what does it tell you?",
            ],
            "behavioral": [
                "Tell me about a data analysis project you worked on recently.",
                "Describe a time you had to present data findings to someone non-technical.",
            ],
            "system": [
                "Design a basic data pipeline to analyze customer purchase data.",
            ],
        },
        "mid": {
            "technical": [
                "Explain how you would handle class imbalance in a dataset.",
                "Describe the difference between supervised and unsupervised learning with examples.",
                "How would you evaluate the performance of a regression model?",
                "What are ensemble methods and when would you use them?",
                "How do you perform feature selection and why is it important?",
            ],
            "behavioral": [
                "Tell me about a time you explained complex data insights to non-technical stakeholders.",
                "Describe a situation where you had to clean messy or incomplete data.",
            ],
            "system": [
                "Design a recommendation system for an e-commerce platform.",
            ],
        },
        "senior": {
            "technical": [
                "How would you design an ML pipeline that serves predictions at scale with low latency?",
                "Explain the trade-offs between deep learning and traditional ML for tabular data.",
                "How do you implement A/B testing with statistical rigor for ML model deployments?",
                "Describe your approach to model monitoring and detecting data drift in production.",
                "How would you build a feature store for a large data science team?",
            ],
            "behavioral": [
                "Tell me about a time you had to choose between model accuracy and interpretability.",
                "Describe how you've built and led a data science team or initiative.",
            ],
            "system": [
                "Design an end-to-end ML platform with experiment tracking, model registry, and automated retraining.",
            ],
        },
    },
    "DevOps Engineer": {
        "junior": {
            "technical": [
                "What is version control and why is Git important?",
                "Explain the difference between a virtual machine and a container.",
                "What is CI/CD and why is it useful?",
                "What is the purpose of a load balancer?",
                "Describe what a Dockerfile is and how you'd write a basic one.",
            ],
            "behavioral": [
                "Tell me about a time you automated a manual task.",
                "Describe a situation where you had to troubleshoot a deployment issue.",
            ],
            "system": [
                "Design a simple deployment pipeline for a web application.",
            ],
        },
        "mid": {
            "technical": [
                "Explain the difference between Docker and Kubernetes.",
                "How would you design a CI/CD pipeline for a microservices architecture?",
                "Describe how you'd monitor and scale applications in production.",
                "What is infrastructure as code and which tools have you used?",
                "How do you manage secrets and configurations across environments?",
            ],
            "behavioral": [
                "Tell me about a time you resolved a critical production outage.",
                "Describe a situation where you had to enforce infrastructure-as-code practices.",
            ],
            "system": [
                "Design a fault-tolerant deployment architecture across multiple regions.",
            ],
        },
        "senior": {
            "technical": [
                "How would you design a multi-cloud disaster recovery strategy?",
                "Explain your approach to implementing GitOps at scale across multiple teams.",
                "How do you handle service mesh implementation for microservices observability?",
                "Describe your strategy for managing Kubernetes clusters with hundreds of services.",
                "How would you implement canary deployments with automatic rollback based on SLOs?",
            ],
            "behavioral": [
                "Tell me about a time you drove a major infrastructure migration.",
                "Describe how you've established SRE practices and reliability culture in an organization.",
            ],
            "system": [
                "Design a platform engineering solution that enables self-service infrastructure for development teams.",
            ],
        },
    },
    "UI/UX Designer": {
        "junior": {
            "technical": [
                "What is the difference between UI and UX design?",
                "Explain the purpose of wireframes in the design process.",
                "What are design principles like contrast, alignment, and proximity?",
                "How do you choose colors and typography for a project?",
                "What tools do you use for prototyping?",
            ],
            "behavioral": [
                "Tell me about a design you created that you're proud of.",
                "Describe a time you received critical feedback on a design.",
            ],
            "system": [
                "Design a simple signup flow for a mobile app.",
            ],
        },
        "mid": {
            "technical": [
                "Explain the difference between wireframes, mockups, and prototypes.",
                "How would you conduct usability testing for a new feature?",
                "Describe how you'd apply design systems across multiple products.",
                "What is information architecture and how does it affect UX?",
                "How do you balance aesthetics with accessibility?",
            ],
            "behavioral": [
                "Tell me about a time you advocated for user needs against business pressure.",
                "Describe a situation where you collaborated with developers to refine a design.",
            ],
            "system": [
                "Design a mobile onboarding flow that maximizes user retention.",
            ],
        },
        "senior": {
            "technical": [
                "How would you build and govern a design system for a large organization?",
                "Explain your approach to measuring design impact through quantitative metrics.",
                "How do you integrate user research findings into strategic product decisions?",
                "Describe how you'd lead a design team through a major product redesign.",
                "What is your approach to designing for internationalization and cultural differences?",
            ],
            "behavioral": [
                "Tell me about a time you influenced product strategy through design thinking.",
                "Describe how you've mentored designers and elevated the design culture at a company.",
            ],
            "system": [
                "Design a cross-platform design system with token-based theming for multiple brands.",
            ],
        },
    },
    "General Software Engineer": {
        "junior": {
            "technical": [
                "What is the difference between a stack and a queue?",
                "Explain what an API is and how it works.",
                "What are the basic principles of object-oriented programming?",
                "How does HTTP work? What are GET and POST requests?",
                "What is the difference between an array and a linked list?",
            ],
            "behavioral": [
                "Tell me about a coding project you worked on recently.",
                "Describe a time you got stuck on a bug and how you solved it.",
            ],
            "system": [
                "Design a simple URL shortener service.",
            ],
        },
        "mid": {
            "technical": [
                "Walk through how you'd design a rate limiter for an API.",
                "Explain CAP theorem trade-offs in distributed systems.",
                "How do you ensure thread safety in a multi-threaded application?",
                "What are design patterns and which ones have you used?",
                "How would you optimize a slow database query?",
            ],
            "behavioral": [
                "Tell me about a time you handled conflicting stakeholder priorities.",
                "Describe a situation where you improved a team's development process.",
            ],
            "system": [
                "Design a logging pipeline with alerting for anomalies.",
            ],
        },
        "senior": {
            "technical": [
                "How would you design a distributed system that handles eventual consistency?",
                "Explain your approach to designing systems for 99.99% availability.",
                "How do you handle backward compatibility when evolving public APIs?",
                "Describe your strategy for decomposing a monolith into microservices.",
                "How would you implement a distributed lock across multiple services?",
            ],
            "behavioral": [
                "Tell me about a time you made a difficult technical decision that impacted multiple teams.",
                "Describe how you've driven engineering excellence and best practices across an organization.",
            ],
            "system": [
                "Design a real-time notification system that supports millions of concurrent users.",
            ],
        },
    },
}


def sample_questions(role: str, seniority: str = "mid", count: int = 5):
    """
    Sample questions based on role AND seniority level.
    Returns a list of dicts with category, text, and difficulty.
    """
    role_bank = DEFAULT_QUESTIONS.get(role, DEFAULT_QUESTIONS["General Software Engineer"])
    seniority = seniority.lower().strip()
    
    # Get questions for the selected seniority level, fallback to mid
    level_bank = role_bank.get(seniority, role_bank.get("mid", {}))
    difficulty = SENIORITY_DIFFICULTY.get(seniority, 2)

    technical = level_bank.get("technical", [])
    behavioral = level_bank.get("behavioral", [])
    system = level_bank.get("system", [])

    # Build the merged list with proper categories
    merged = []
    for q in technical:
        merged.append({"category": "technical", "text": q, "difficulty": difficulty})
    for q in behavioral:
        merged.append({"category": "behavioral", "text": q, "difficulty": difficulty})
    for q in system:
        merged.append({"category": "system", "text": q, "difficulty": difficulty})

    # Shuffle to provide variety across sessions
    random.shuffle(merged)
    if len(merged) >= count:
        return merged[:count]

    # If requested count is larger than role bank, pad with generic interview prompts.
    # This supports configurable sessions up to 25 questions without empty slots.
    generic_extras = [
        {"category": "technical", "text": f"Explain a challenging {role} problem you solved recently and how you validated your solution.", "difficulty": difficulty},
        {"category": "technical", "text": f"What common mistakes do candidates make in {role} interviews at the {seniority} level, and how would you avoid them?", "difficulty": difficulty},
        {"category": "technical", "text": f"How would you debug a production issue in a {role} workflow when the root cause is unclear?", "difficulty": difficulty},
        {"category": "behavioral", "text": "Describe a conflict in your team and how you resolved it while keeping delivery on track.", "difficulty": difficulty},
        {"category": "behavioral", "text": "Tell me about a time your first approach failed. What changed in your second attempt?", "difficulty": difficulty},
        {"category": "behavioral", "text": "How do you prioritize tasks when deadlines are tight and requirements keep changing?", "difficulty": difficulty},
        {"category": "system", "text": f"Design a scalable {role} workflow and explain trade-offs between speed, quality, and maintainability.", "difficulty": difficulty},
        {"category": "system", "text": "How would you measure success for your solution in production and what metrics would you track?", "difficulty": difficulty},
        {"category": "system", "text": "If your design starts failing under load, what would be your first 3 mitigation steps?", "difficulty": difficulty},
    ]

    pool = merged + generic_extras
    random.shuffle(pool)

    out = []
    while len(out) < count:
        out.append(pool[len(out) % len(pool)])

    # Ensure each question is a separate dict object
    return [dict(item) for item in out[:count]]
