
"""Sample engineering question and rubric."""
SAMPLE_QUESTION = (
    "Explain the difference between one-way and two-way reinforced concrete slabs. "
    "State the load-transfer behaviour and the usual span-ratio criterion."
)
SAMPLE_RUBRIC = [
    {"criterion": "Load transfer", "max_marks": 3,
     "description": "one-way slab load transferred mainly in one direction; two-way slab transfers load in two directions"},
    {"criterion": "Support and bending behaviour", "max_marks": 3,
     "description": "one-way bending mainly across shorter span; two-way bending in both directions with four-side support"},
    {"criterion": "Span ratio", "max_marks": 2,
     "description": "shorter span to longer span ratio greater than or equal to 0.5 for two-way action; less than 0.5 one-way action, subject to support conditions"},
    {"criterion": "Clarity and engineering terminology", "max_marks": 2,
     "description": "clear comparison, correct terminology, concise explanation"}
]
SAMPLE_ANSWER = (
    "A one-way slab carries load mainly in the shorter span direction and bends primarily in one direction. "
    "A two-way slab transfers load in both directions and bends in both directions, generally when supported "
    "on all four sides. If the shorter-to-longer span ratio is at least 0.5, the slab generally behaves as "
    "a two-way slab; below 0.5 it generally behaves as a one-way slab. Actual behaviour also depends on "
    "support conditions and continuity."
)
