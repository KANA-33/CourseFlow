export const DATA = {
  "today": "2026-10-29",
  "semester": "Fall 2026",
  "courses": [
    {
      "id": "cs",
      "code": "CSC 421",
      "name": "Design & Analysis of Algorithms",
      "short": "Algorithms",
      "color": "purple",
      "grading": [
        {
          "id": "exam",
          "name": "Exams",
          "weight": 40
        },
        {
          "id": "assignment",
          "name": "Assignments",
          "weight": 40
        },
        {
          "id": "quiz",
          "name": "Quizzes",
          "weight": 20
        }
      ],
      "syllabus": {
        "name": "CSC-421-Syllabus.pdf",
        "pages": 1
      }
    },
    {
      "id": "db",
      "code": "CSC 336",
      "name": "Database Management Systems",
      "short": "Databases",
      "color": "blue",
      "grading": [
        {
          "id": "exam",
          "name": "Exams",
          "weight": 35
        },
        {
          "id": "assignment",
          "name": "Assignments",
          "weight": 45
        },
        {
          "id": "quiz",
          "name": "Quizzes",
          "weight": 20
        }
      ],
      "syllabus": {
        "name": "CSC-336-Syllabus.pdf",
        "pages": 1
      }
    },
    {
      "id": "cap",
      "code": "CSC 493",
      "name": "Computer Science Capstone",
      "short": "Capstone",
      "color": "orange",
      "grading": [
        {
          "id": "presentation",
          "name": "Presentations",
          "weight": 40
        },
        {
          "id": "milestone",
          "name": "Milestones",
          "weight": 40
        },
        {
          "id": "participation",
          "name": "Participation",
          "weight": 20
        }
      ],
      "syllabus": {
        "name": "CSC-493-Syllabus.pdf",
        "pages": 1
      }
    }
  ],
  "lessons": [
    {
      "id": "cs9",
      "course": "cs",
      "number": 9,
      "title": "Dynamic programming",
      "date": "2026-10-27",
      "preview": [
        "Break the problem into reusable subproblems.",
        "Define a state, recurrence, and base cases."
      ],
      "review": [
        "Break the problem into reusable subproblems.",
        "Define a state, recurrence, and base cases.",
        "Compare memoization with tabulation."
      ],
      "resource": "Dynamic programming introduction",
      "url": "https://www.youtube.com/results?search_query=MIT+OpenCourseWare+dynamic+programming",
      "quiz": [
        {
          "q": "When is dynamic programming particularly useful?",
          "options": [
            "When subproblems overlap and solutions have optimal substructure",
            "Only when every input is already sorted",
            "When there are no subproblems"
          ],
          "answer": 0,
          "why": "Overlapping subproblems allow results to be reused, while optimal substructure lets smaller solutions compose into a larger one."
        },
        {
          "q": "What is the main difference between memoization and tabulation?",
          "options": [
            "They always have different answers",
            "Memoization is top-down; tabulation is bottom-up",
            "Tabulation cannot reuse results"
          ],
          "answer": 1,
          "why": "Memoization caches recursive calls as needed. Tabulation computes states iteratively in a dependency order."
        },
        {
          "q": "If there are n states and each needs O(n) work, what is the total time?",
          "options": [
            "O(1)",
            "O(n)",
            "O(n²)"
          ],
          "answer": 2,
          "why": "Multiply the number of states by the work per state: n × O(n) = O(n²)."
        }
      ]
    },
    {
      "id": "cs10",
      "course": "cs",
      "number": 10,
      "title": "Greedy algorithms",
      "date": "2026-10-30",
      "preview": [
        "Choose the best available local option.",
        "Check whether local choices lead to a global optimum."
      ],
      "review": [
        "Choose the best available local option.",
        "Check whether local choices lead to a global optimum.",
        "Use interval scheduling as a worked example."
      ],
      "resource": "Greedy algorithms",
      "url": "https://www.youtube.com/results?search_query=Greedy%20algorithms%20university%20lecture",
      "quiz": [
        {
          "q": "What does a greedy algorithm choose at each step?",
          "options": [
            "The best local option",
            "Every possible solution",
            "A random option"
          ],
          "answer": 0,
          "why": "Greedy methods commit to the best available local choice."
        },
        {
          "q": "Is a greedy choice always globally optimal?",
          "options": [
            "Yes",
            "No, the problem needs a suitable greedy-choice property",
            "Only if the input is large"
          ],
          "answer": 1,
          "why": "Greedy choices work only when the problem supports them."
        },
        {
          "q": "For maximum non-overlapping intervals, which is the standard greedy choice?",
          "options": [
            "Longest duration first",
            "Latest start first",
            "Earliest finish first"
          ],
          "answer": 2,
          "why": "The earliest finish leaves the most room for later intervals."
        }
      ]
    },
    {
      "id": "db9",
      "course": "db",
      "number": 9,
      "title": "Normalization",
      "date": "2026-10-27",
      "preview": [
        "Use functional dependencies to describe relationships.",
        "Identify candidate keys and update anomalies."
      ],
      "review": [
        "Use functional dependencies to describe relationships.",
        "Identify candidate keys and update anomalies.",
        "Decompose tables without losing information."
      ],
      "resource": "Database normalization walkthrough",
      "url": "https://www.youtube.com/results?search_query=database+normalization+university+lecture",
      "quiz": [
        {
          "q": "What does a functional dependency X → Y mean?",
          "options": [
            "X determines Y",
            "Y must be a primary key",
            "X and Y cannot appear together"
          ],
          "answer": 0,
          "why": "Rows with the same X values must have the same Y values."
        },
        {
          "q": "What is a main goal of normalization?",
          "options": [
            "Duplicate every record",
            "Reduce redundancy and update anomalies",
            "Remove every foreign key"
          ],
          "answer": 1,
          "why": "Normalization structures relations to limit unnecessary duplication and associated anomalies."
        },
        {
          "q": "What should a safe decomposition preserve?",
          "options": [
            "Only the table names",
            "The original row order",
            "A lossless join"
          ],
          "answer": 2,
          "why": "A lossless decomposition allows the original relation to be reconstructed without introducing spurious tuples."
        }
      ]
    },
    {
      "id": "db10",
      "course": "db",
      "number": 10,
      "title": "Transactions & ACID",
      "date": "2026-10-30",
      "preview": [
        "Atomicity: all operations succeed or none do.",
        "Isolation controls concurrent transactions."
      ],
      "review": [
        "Atomicity: all operations succeed or none do.",
        "Isolation controls concurrent transactions.",
        "Durability preserves committed changes."
      ],
      "resource": "Transactions & ACID",
      "url": "https://www.youtube.com/results?search_query=Transactions%20%26%20ACID%20university%20lecture",
      "quiz": [
        {
          "q": "Which ACID property means all-or-nothing?",
          "options": [
            "Atomicity",
            "Isolation",
            "Durability"
          ],
          "answer": 0,
          "why": "Atomicity prevents partial transactions from being committed."
        },
        {
          "q": "Which property concerns concurrent transactions?",
          "options": [
            "Durability",
            "Isolation",
            "Atomicity"
          ],
          "answer": 1,
          "why": "Isolation controls how concurrent transactions affect one another."
        },
        {
          "q": "Which property preserves committed changes?",
          "options": [
            "Atomicity",
            "Isolation",
            "Durability"
          ],
          "answer": 2,
          "why": "Durability keeps committed data after a failure."
        }
      ]
    },
    {
      "id": "cap9",
      "course": "cap",
      "number": 9,
      "title": "Prototype review",
      "date": "2026-10-27",
      "preview": [
        "Explain the student problem.",
        "Show the prototype workflow."
      ],
      "review": [
        "Explain the student problem.",
        "Show the prototype workflow.",
        "Identify the next integration steps."
      ],
      "resource": "How to present a software prototype",
      "url": "https://www.youtube.com/results?search_query=software+prototype+demo+presentation",
      "quiz": [
        {
          "q": "What should a project presentation start with?",
          "options": [
            "The problem being solved",
            "Every line of code",
            "A list of colors"
          ],
          "answer": 0,
          "why": "The problem gives the audience context for the design."
        },
        {
          "q": "What should a prototype walkthrough show?",
          "options": [
            "Only screenshots",
            "A realistic user task",
            "Only the project name"
          ],
          "answer": 1,
          "why": "A realistic task demonstrates how the parts work together."
        },
        {
          "q": "What belongs in the next-steps section?",
          "options": [
            "Only completed work",
            "Unrelated features",
            "Remaining work and evaluation plans"
          ],
          "answer": 2,
          "why": "Next steps explain how the team will develop and assess the project."
        }
      ]
    },
    {
      "id": "cap10",
      "course": "cap",
      "number": 10,
      "title": "User testing",
      "date": "2026-10-30",
      "preview": [
        "Choose a realistic student task.",
        "Observe where the user gets stuck."
      ],
      "review": [
        "Choose a realistic student task.",
        "Observe where the user gets stuck.",
        "Record feedback before changing the interface."
      ],
      "resource": "User testing",
      "url": "https://www.youtube.com/results?search_query=User%20testing%20university%20lecture",
      "quiz": [
        {
          "q": "What should a usability test start with?",
          "options": [
            "A realistic user task",
            "A new color palette",
            "A sales pitch"
          ],
          "answer": 0,
          "why": "A realistic task lets you observe the workflow."
        },
        {
          "q": "What is useful evidence during a test?",
          "options": [
            "Only compliments",
            "Where users hesitate or get stuck",
            "The developer’s assumptions"
          ],
          "answer": 1,
          "why": "Observed problems guide meaningful improvements."
        },
        {
          "q": "What should happen before redesigning?",
          "options": [
            "Delete the prototype",
            "Ignore the session",
            "Record and review feedback"
          ],
          "answer": 2,
          "why": "Review the evidence before deciding what to change."
        }
      ]
    }
  ],
  "materials": [
    {
      "id": "cs-w1-slides",
      "course": "cs",
      "week": "cs-w1",
      "title": "Course introduction slides",
      "date": "2026-08-24",
      "kind": "Slides",
      "points": [
        "Lecture overview: Course introduction.",
        "Key ideas, worked examples, and class exercises."
      ]
    },
    {
      "id": "cs-w2-slides",
      "course": "cs",
      "week": "cs-w2",
      "title": "Asymptotic analysis slides",
      "date": "2026-08-31",
      "kind": "Slides",
      "points": [
        "Lecture overview: Asymptotic analysis.",
        "Key ideas, worked examples, and class exercises."
      ]
    },
    {
      "id": "cs-w3-slides",
      "course": "cs",
      "week": "cs-w3",
      "title": "Recursion slides",
      "date": "2026-09-07",
      "kind": "Slides",
      "points": [
        "Lecture overview: Recursion.",
        "Key ideas, worked examples, and class exercises."
      ]
    },
    {
      "id": "cs-w4-slides",
      "course": "cs",
      "week": "cs-w4",
      "title": "Divide and conquer slides",
      "date": "2026-09-14",
      "kind": "Slides",
      "points": [
        "Lecture overview: Divide and conquer.",
        "Key ideas, worked examples, and class exercises."
      ]
    },
    {
      "id": "cs-w5-slides",
      "course": "cs",
      "week": "cs-w5",
      "title": "Sorting slides",
      "date": "2026-09-21",
      "kind": "Slides",
      "points": [
        "Lecture overview: Sorting.",
        "Key ideas, worked examples, and class exercises."
      ]
    },
    {
      "id": "cs-w6-slides",
      "course": "cs",
      "week": "cs-w6",
      "title": "Search trees slides",
      "date": "2026-09-28",
      "kind": "Slides",
      "points": [
        "Lecture overview: Search trees.",
        "Key ideas, worked examples, and class exercises."
      ]
    },
    {
      "id": "cs-w7-slides",
      "course": "cs",
      "week": "cs-w7",
      "title": "Graph algorithms slides",
      "date": "2026-10-05",
      "kind": "Slides",
      "points": [
        "Lecture overview: Graph algorithms.",
        "Key ideas, worked examples, and class exercises."
      ]
    },
    {
      "id": "cs-w8-slides",
      "course": "cs",
      "week": "cs-w8",
      "title": "Shortest paths slides",
      "date": "2026-10-12",
      "kind": "Slides",
      "points": [
        "Lecture overview: Shortest paths.",
        "Key ideas, worked examples, and class exercises."
      ]
    },
    {
      "id": "cs-w9-slides",
      "course": "cs",
      "week": "cs-w9",
      "title": "Optimization slides",
      "date": "2026-10-19",
      "kind": "Slides",
      "points": [
        "Lecture overview: Optimization.",
        "Key ideas, worked examples, and class exercises."
      ]
    },
    {
      "id": "cs9-notes",
      "course": "cs",
      "lesson": "cs9",
      "title": "Lecture 9 · Dynamic programming",
      "date": "2026-10-26",
      "kind": "Lecture notes",
      "points": [
        "Break the problem into reusable subproblems.",
        "Define a state, recurrence, and base cases.",
        "Compare memoization with tabulation."
      ],
      "week": "cs-w10"
    },
    {
      "id": "cs10-notes",
      "course": "cs",
      "lesson": "cs10",
      "title": "Lecture 10 · Greedy algorithms",
      "date": "2026-10-28",
      "kind": "Lecture notes",
      "points": [
        "Choose the best available local option.",
        "Check whether local choices lead to a global optimum.",
        "Use interval scheduling as a worked example."
      ],
      "week": "cs-w10"
    },
    {
      "id": "cs-w10-reading",
      "course": "cs",
      "week": "cs-w10",
      "title": "Week 10 reading notes",
      "date": "2026-10-28",
      "kind": "Reading",
      "points": [
        "Read the lecture examples before the next class.",
        "Bring one question for discussion."
      ]
    },
    {
      "id": "db-w1-slides",
      "course": "db",
      "week": "db-w1",
      "title": "Course introduction slides",
      "date": "2026-08-24",
      "kind": "Slides",
      "points": [
        "Lecture overview: Course introduction.",
        "Key ideas, worked examples, and class exercises."
      ]
    },
    {
      "id": "db-w2-slides",
      "course": "db",
      "week": "db-w2",
      "title": "Relational model slides",
      "date": "2026-08-31",
      "kind": "Slides",
      "points": [
        "Lecture overview: Relational model.",
        "Key ideas, worked examples, and class exercises."
      ]
    },
    {
      "id": "db-w3-slides",
      "course": "db",
      "week": "db-w3",
      "title": "SQL basics slides",
      "date": "2026-09-07",
      "kind": "Slides",
      "points": [
        "Lecture overview: SQL basics.",
        "Key ideas, worked examples, and class exercises."
      ]
    },
    {
      "id": "db-w4-slides",
      "course": "db",
      "week": "db-w4",
      "title": "Joins slides",
      "date": "2026-09-14",
      "kind": "Slides",
      "points": [
        "Lecture overview: Joins.",
        "Key ideas, worked examples, and class exercises."
      ]
    },
    {
      "id": "db-w5-slides",
      "course": "db",
      "week": "db-w5",
      "title": "Constraints slides",
      "date": "2026-09-21",
      "kind": "Slides",
      "points": [
        "Lecture overview: Constraints.",
        "Key ideas, worked examples, and class exercises."
      ]
    },
    {
      "id": "db-w6-slides",
      "course": "db",
      "week": "db-w6",
      "title": "Schema design slides",
      "date": "2026-09-28",
      "kind": "Slides",
      "points": [
        "Lecture overview: Schema design.",
        "Key ideas, worked examples, and class exercises."
      ]
    },
    {
      "id": "db-w7-slides",
      "course": "db",
      "week": "db-w7",
      "title": "Functional dependencies slides",
      "date": "2026-10-05",
      "kind": "Slides",
      "points": [
        "Lecture overview: Functional dependencies.",
        "Key ideas, worked examples, and class exercises."
      ]
    },
    {
      "id": "db-w8-slides",
      "course": "db",
      "week": "db-w8",
      "title": "Normal forms slides",
      "date": "2026-10-12",
      "kind": "Slides",
      "points": [
        "Lecture overview: Normal forms.",
        "Key ideas, worked examples, and class exercises."
      ]
    },
    {
      "id": "db-w9-slides",
      "course": "db",
      "week": "db-w9",
      "title": "Database design slides",
      "date": "2026-10-19",
      "kind": "Slides",
      "points": [
        "Lecture overview: Database design.",
        "Key ideas, worked examples, and class exercises."
      ]
    },
    {
      "id": "db9-notes",
      "course": "db",
      "lesson": "db9",
      "title": "Lecture 9 · Normalization",
      "date": "2026-10-26",
      "kind": "Lecture notes",
      "points": [
        "Use functional dependencies to describe relationships.",
        "Identify candidate keys and update anomalies.",
        "Decompose tables without losing information."
      ],
      "week": "db-w10"
    },
    {
      "id": "db10-notes",
      "course": "db",
      "lesson": "db10",
      "title": "Lecture 10 · Transactions & ACID",
      "date": "2026-10-28",
      "kind": "Lecture notes",
      "points": [
        "Atomicity: all operations succeed or none do.",
        "Isolation controls concurrent transactions.",
        "Durability preserves committed changes."
      ],
      "week": "db-w10"
    },
    {
      "id": "db-w10-reading",
      "course": "db",
      "week": "db-w10",
      "title": "Week 10 reading notes",
      "date": "2026-10-28",
      "kind": "Reading",
      "points": [
        "Read the lecture examples before the next class.",
        "Bring one question for discussion."
      ]
    },
    {
      "id": "cap-w1-slides",
      "course": "cap",
      "week": "cap-w1",
      "title": "Course introduction slides",
      "date": "2026-08-24",
      "kind": "Slides",
      "points": [
        "Lecture overview: Course introduction.",
        "Key ideas, worked examples, and class exercises."
      ]
    },
    {
      "id": "cap-w2-slides",
      "course": "cap",
      "week": "cap-w2",
      "title": "Project ideas slides",
      "date": "2026-08-31",
      "kind": "Slides",
      "points": [
        "Lecture overview: Project ideas.",
        "Key ideas, worked examples, and class exercises."
      ]
    },
    {
      "id": "cap-w3-slides",
      "course": "cap",
      "week": "cap-w3",
      "title": "Problem definition slides",
      "date": "2026-09-07",
      "kind": "Slides",
      "points": [
        "Lecture overview: Problem definition.",
        "Key ideas, worked examples, and class exercises."
      ]
    },
    {
      "id": "cap-w4-slides",
      "course": "cap",
      "week": "cap-w4",
      "title": "Prior work slides",
      "date": "2026-09-14",
      "kind": "Slides",
      "points": [
        "Lecture overview: Prior work.",
        "Key ideas, worked examples, and class exercises."
      ]
    },
    {
      "id": "cap-w5-slides",
      "course": "cap",
      "week": "cap-w5",
      "title": "Requirements slides",
      "date": "2026-09-21",
      "kind": "Slides",
      "points": [
        "Lecture overview: Requirements.",
        "Key ideas, worked examples, and class exercises."
      ]
    },
    {
      "id": "cap-w6-slides",
      "course": "cap",
      "week": "cap-w6",
      "title": "Project proposal slides",
      "date": "2026-09-28",
      "kind": "Slides",
      "points": [
        "Lecture overview: Project proposal.",
        "Key ideas, worked examples, and class exercises."
      ]
    },
    {
      "id": "cap-w7-slides",
      "course": "cap",
      "week": "cap-w7",
      "title": "System design slides",
      "date": "2026-10-05",
      "kind": "Slides",
      "points": [
        "Lecture overview: System design.",
        "Key ideas, worked examples, and class exercises."
      ]
    },
    {
      "id": "cap-w8-slides",
      "course": "cap",
      "week": "cap-w8",
      "title": "Team planning slides",
      "date": "2026-10-12",
      "kind": "Slides",
      "points": [
        "Lecture overview: Team planning.",
        "Key ideas, worked examples, and class exercises."
      ]
    },
    {
      "id": "cap-w9-slides",
      "course": "cap",
      "week": "cap-w9",
      "title": "Prototype design slides",
      "date": "2026-10-19",
      "kind": "Slides",
      "points": [
        "Lecture overview: Prototype design.",
        "Key ideas, worked examples, and class exercises."
      ]
    },
    {
      "id": "cap9-notes",
      "course": "cap",
      "lesson": "cap9",
      "title": "Lecture 9 · Prototype review",
      "date": "2026-10-26",
      "kind": "Lecture notes",
      "points": [
        "Explain the student problem.",
        "Show the prototype workflow.",
        "Identify the next integration steps."
      ],
      "week": "cap-w10"
    },
    {
      "id": "cap10-notes",
      "course": "cap",
      "lesson": "cap10",
      "title": "Lecture 10 · User testing",
      "date": "2026-10-28",
      "kind": "Lecture notes",
      "points": [
        "Choose a realistic student task.",
        "Observe where the user gets stuck.",
        "Record feedback before changing the interface."
      ],
      "week": "cap-w10"
    },
    {
      "id": "cap-w10-reading",
      "course": "cap",
      "week": "cap-w10",
      "title": "Week 10 reading notes",
      "date": "2026-10-28",
      "kind": "Reading",
      "points": [
        "Read the lecture examples before the next class.",
        "Bring one question for discussion."
      ]
    }
  ],
  "tasks": [
    {
      "id": "t1",
      "course": "cs",
      "title": "Problem set 4",
      "type": "Assignment",
      "due": "2026-10-30",
      "effort": 3,
      "importance": 5,
      "reason": "Due tomorrow · 3 hours estimated.",
      "lesson": "cs9",
      "plannedDate": "2026-10-29",
      "dueTime": "23:59"
    },
    {
      "id": "t2",
      "course": "cap",
      "title": "Progress presentation",
      "type": "Presentation",
      "due": "2026-10-29",
      "effort": 1,
      "importance": 5,
      "reason": "Due today before class.",
      "lesson": "cap9",
      "plannedDate": "2026-10-29",
      "dueTime": "15:00"
    },
    {
      "id": "t3",
      "course": "db",
      "title": "Relational schema design",
      "type": "Assignment",
      "due": "2026-11-02",
      "effort": 2,
      "importance": 4,
      "reason": "Allow time to review the schema.",
      "lesson": "db9",
      "plannedDate": "2026-10-30",
      "dueTime": "23:59"
    },
    {
      "id": "t4",
      "course": "cs",
      "title": "Prepare for algorithms quiz",
      "type": "Exam prep",
      "due": "2026-11-03",
      "effort": 1.5,
      "importance": 4,
      "reason": "Quiz in 5 days · review both topics.",
      "lesson": "cs9",
      "mode": "exam",
      "plannedDate": "2026-10-29",
      "dueTime": "09:30"
    },
    {
      "id": "t5",
      "course": "db",
      "title": "Preview transactions",
      "type": "Preview",
      "due": "2026-10-30",
      "effort": 0.25,
      "importance": 3,
      "reason": "Before the next class.",
      "lesson": "db10",
      "mode": "preview",
      "plannedDate": "2026-10-30",
      "dueTime": "10:00"
    },
    {
      "id": "t6",
      "course": "cs",
      "title": "Preview greedy algorithms",
      "type": "Preview",
      "due": "2026-10-30",
      "effort": 0.25,
      "importance": 3,
      "reason": "Before the next class.",
      "lesson": "cs10",
      "mode": "preview",
      "plannedDate": "2026-10-29",
      "dueTime": "10:00"
    },
    {
      "id": "t7",
      "course": "db",
      "title": "Review normalization",
      "type": "Review",
      "due": "2026-10-29",
      "effort": 0.5,
      "importance": 3,
      "reason": "Revisit the last lecture.",
      "lesson": "db9",
      "mode": "review",
      "plannedDate": "2026-10-29",
      "dueTime": "23:59"
    },
    {
      "id": "t8",
      "course": "cs",
      "title": "Algorithms quiz",
      "type": "Exam",
      "due": "2026-11-03",
      "dueTime": "10:00",
      "plannedDate": "2026-11-03",
      "effort": 0.5,
      "importance": 4,
      "reason": "In-class quiz.",
      "lesson": "cs9",
      "mode": "review"
    }
  ],
  "exams": [
    {
      "id": "cs-quiz",
      "course": "cs",
      "title": "Algorithms quiz",
      "date": "2026-11-03",
      "steps": [
        {
          "date": "2026-10-29",
          "title": "Review dynamic programming",
          "lesson": "cs9",
          "mode": "review"
        },
        {
          "date": "2026-10-30",
          "title": "Review greedy algorithms",
          "lesson": "cs10",
          "mode": "review"
        },
        {
          "date": "2026-11-02",
          "title": "Practice & revisit mistakes",
          "lesson": "cs9",
          "mode": "quiz"
        }
      ]
    }
  ],
  "schedule": [
    {
      "id": "cs-exam1",
      "course": "cs",
      "title": "Midterm exam",
      "category": "exam",
      "due": "2026-10-15",
      "status": "graded",
      "score": 84,
      "possible": 100
    },
    {
      "id": "cs-ps1",
      "course": "cs",
      "title": "Problem set 1",
      "category": "assignment",
      "due": "2026-09-18",
      "status": "graded",
      "score": 18,
      "possible": 20
    },
    {
      "id": "cs-ps2",
      "course": "cs",
      "title": "Problem set 2",
      "category": "assignment",
      "due": "2026-10-09",
      "status": "graded",
      "score": 27,
      "possible": 30
    },
    {
      "id": "cs-q1",
      "course": "cs",
      "title": "Quiz 1",
      "category": "quiz",
      "due": "2026-10-16",
      "status": "graded",
      "score": 9,
      "possible": 10
    },
    {
      "id": "cs-ps4",
      "course": "cs",
      "title": "Problem set 4",
      "category": "assignment",
      "due": "2026-10-30",
      "status": "upcoming",
      "score": null,
      "possible": 30
    },
    {
      "id": "cs-q2",
      "course": "cs",
      "title": "Algorithms quiz",
      "category": "quiz",
      "due": "2026-11-03",
      "status": "upcoming",
      "score": null,
      "possible": 10
    },
    {
      "id": "cs-final",
      "course": "cs",
      "title": "Final exam",
      "category": "exam",
      "due": "2026-12-10",
      "status": "upcoming",
      "score": null,
      "possible": 100
    },
    {
      "id": "db-exam1",
      "course": "db",
      "title": "Midterm exam",
      "category": "exam",
      "due": "2026-10-14",
      "status": "graded",
      "score": 76,
      "possible": 100
    },
    {
      "id": "db-a1",
      "course": "db",
      "title": "Schema exercise",
      "category": "assignment",
      "due": "2026-10-07",
      "status": "graded",
      "score": 46,
      "possible": 50
    },
    {
      "id": "db-q1",
      "course": "db",
      "title": "Normalization quiz",
      "category": "quiz",
      "due": "2026-10-21",
      "status": "graded",
      "score": 8,
      "possible": 10
    },
    {
      "id": "db-a2",
      "course": "db",
      "title": "SQL worksheet",
      "category": "assignment",
      "due": "2026-10-23",
      "status": "missing",
      "score": null,
      "possible": 20
    },
    {
      "id": "db-a3",
      "course": "db",
      "title": "Relational schema design",
      "category": "assignment",
      "due": "2026-11-02",
      "status": "upcoming",
      "score": null,
      "possible": 30
    },
    {
      "id": "db-final",
      "course": "db",
      "title": "Final exam",
      "category": "exam",
      "due": "2026-12-09",
      "status": "upcoming",
      "score": null,
      "possible": 100
    },
    {
      "id": "cap-p1",
      "course": "cap",
      "title": "Project proposal presentation",
      "category": "presentation",
      "due": "2026-10-08",
      "status": "graded",
      "score": 88,
      "possible": 100
    },
    {
      "id": "cap-m1",
      "course": "cap",
      "title": "Project proposal",
      "category": "milestone",
      "due": "2026-10-16",
      "status": "graded",
      "score": 18,
      "possible": 20
    },
    {
      "id": "cap-part",
      "course": "cap",
      "title": "Team participation",
      "category": "participation",
      "due": "2026-10-22",
      "status": "graded",
      "score": 9,
      "possible": 10
    },
    {
      "id": "cap-m2",
      "course": "cap",
      "title": "Architecture draft",
      "category": "milestone",
      "due": "2026-10-28",
      "status": "submitted",
      "score": null,
      "possible": 20
    },
    {
      "id": "cap-progress",
      "course": "cap",
      "title": "Progress presentation",
      "category": "presentation",
      "due": "2026-10-29",
      "status": "upcoming",
      "score": null,
      "possible": 100
    },
    {
      "id": "cap-final",
      "course": "cap",
      "title": "Final presentation",
      "category": "presentation",
      "due": "2026-12-10",
      "status": "upcoming",
      "score": null,
      "possible": 100
    }
  ],
  "weeks": [
    {
      "id": "cs-w1",
      "course": "cs",
      "number": 1,
      "start": "2026-08-24",
      "end": "2026-08-30"
    },
    {
      "id": "cs-w2",
      "course": "cs",
      "number": 2,
      "start": "2026-08-31",
      "end": "2026-09-06"
    },
    {
      "id": "cs-w3",
      "course": "cs",
      "number": 3,
      "start": "2026-09-07",
      "end": "2026-09-13"
    },
    {
      "id": "cs-w4",
      "course": "cs",
      "number": 4,
      "start": "2026-09-14",
      "end": "2026-09-20"
    },
    {
      "id": "cs-w5",
      "course": "cs",
      "number": 5,
      "start": "2026-09-21",
      "end": "2026-09-27"
    },
    {
      "id": "cs-w6",
      "course": "cs",
      "number": 6,
      "start": "2026-09-28",
      "end": "2026-10-04"
    },
    {
      "id": "cs-w7",
      "course": "cs",
      "number": 7,
      "start": "2026-10-05",
      "end": "2026-10-11"
    },
    {
      "id": "cs-w8",
      "course": "cs",
      "number": 8,
      "start": "2026-10-12",
      "end": "2026-10-18"
    },
    {
      "id": "cs-w9",
      "course": "cs",
      "number": 9,
      "start": "2026-10-19",
      "end": "2026-10-25"
    },
    {
      "id": "cs-w10",
      "course": "cs",
      "number": 10,
      "start": "2026-10-26",
      "end": "2026-11-01"
    },
    {
      "id": "db-w1",
      "course": "db",
      "number": 1,
      "start": "2026-08-24",
      "end": "2026-08-30"
    },
    {
      "id": "db-w2",
      "course": "db",
      "number": 2,
      "start": "2026-08-31",
      "end": "2026-09-06"
    },
    {
      "id": "db-w3",
      "course": "db",
      "number": 3,
      "start": "2026-09-07",
      "end": "2026-09-13"
    },
    {
      "id": "db-w4",
      "course": "db",
      "number": 4,
      "start": "2026-09-14",
      "end": "2026-09-20"
    },
    {
      "id": "db-w5",
      "course": "db",
      "number": 5,
      "start": "2026-09-21",
      "end": "2026-09-27"
    },
    {
      "id": "db-w6",
      "course": "db",
      "number": 6,
      "start": "2026-09-28",
      "end": "2026-10-04"
    },
    {
      "id": "db-w7",
      "course": "db",
      "number": 7,
      "start": "2026-10-05",
      "end": "2026-10-11"
    },
    {
      "id": "db-w8",
      "course": "db",
      "number": 8,
      "start": "2026-10-12",
      "end": "2026-10-18"
    },
    {
      "id": "db-w9",
      "course": "db",
      "number": 9,
      "start": "2026-10-19",
      "end": "2026-10-25"
    },
    {
      "id": "db-w10",
      "course": "db",
      "number": 10,
      "start": "2026-10-26",
      "end": "2026-11-01"
    },
    {
      "id": "cap-w1",
      "course": "cap",
      "number": 1,
      "start": "2026-08-24",
      "end": "2026-08-30"
    },
    {
      "id": "cap-w2",
      "course": "cap",
      "number": 2,
      "start": "2026-08-31",
      "end": "2026-09-06"
    },
    {
      "id": "cap-w3",
      "course": "cap",
      "number": 3,
      "start": "2026-09-07",
      "end": "2026-09-13"
    },
    {
      "id": "cap-w4",
      "course": "cap",
      "number": 4,
      "start": "2026-09-14",
      "end": "2026-09-20"
    },
    {
      "id": "cap-w5",
      "course": "cap",
      "number": 5,
      "start": "2026-09-21",
      "end": "2026-09-27"
    },
    {
      "id": "cap-w6",
      "course": "cap",
      "number": 6,
      "start": "2026-09-28",
      "end": "2026-10-04"
    },
    {
      "id": "cap-w7",
      "course": "cap",
      "number": 7,
      "start": "2026-10-05",
      "end": "2026-10-11"
    },
    {
      "id": "cap-w8",
      "course": "cap",
      "number": 8,
      "start": "2026-10-12",
      "end": "2026-10-18"
    },
    {
      "id": "cap-w9",
      "course": "cap",
      "number": 9,
      "start": "2026-10-19",
      "end": "2026-10-25"
    },
    {
      "id": "cap-w10",
      "course": "cap",
      "number": 10,
      "start": "2026-10-26",
      "end": "2026-11-01"
    }
  ],
  "reviewAssessments": [
    {
      "id": "cs-review0",
      "course": "cs",
      "title": "Algorithms quiz",
      "due": "2026-11-03",
      "lessonIds": [
        "cs9"
      ],
      "quizLesson": "cs9"
    },
    {
      "id": "cs-review1",
      "course": "cs",
      "title": "Final exam",
      "due": "2026-12-10",
      "lessonIds": [
        "cs10"
      ],
      "quizLesson": "cs10"
    },
    {
      "id": "db-review0",
      "course": "db",
      "title": "SQL quiz",
      "due": "2026-11-06",
      "lessonIds": [
        "db9"
      ],
      "quizLesson": "db9"
    },
    {
      "id": "db-review1",
      "course": "db",
      "title": "Final exam",
      "due": "2026-12-09",
      "lessonIds": [
        "db10"
      ],
      "quizLesson": "db10"
    },
    {
      "id": "cap-review0",
      "course": "cap",
      "title": "Progress presentation",
      "due": "2026-10-29",
      "lessonIds": [
        "cap9"
      ],
      "quizLesson": "cap9"
    },
    {
      "id": "cap-review1",
      "course": "cap",
      "title": "Final presentation",
      "due": "2026-12-10",
      "lessonIds": [
        "cap10"
      ],
      "quizLesson": "cap10"
    }
  ]
};
