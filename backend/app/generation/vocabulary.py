from rdflib import Namespace

FOAF = Namespace("http://xmlns.com/foaf/0.1/")
AIISO = Namespace("http://purl.org/vocab/aiiso/schema#")
EX = Namespace("https://example.org/national-science/")

# AIISO describes course knowledge groupings; these are individual relations.
ENROLLED_IN = EX.enrolledIn
TEACHES_COURSE = EX.teachesCourse
BLOOD_RELATED_TO = EX.bloodRelatedTo
BIOLOGICAL_SIBLING_OF = EX.biologicalSiblingOf
BIOLOGICAL_PARENT_OF = EX.biologicalParentOf
STUDENT = EX.Student
TEACHER = EX.Teacher
COMMUNITY = FOAF.Group
INTEREST = FOAF.topic_interest
EXPERTISE = EX.expertise
FIELD = EX.field
DIFFICULTY = EX.difficulty
TEACHING_METHOD = EX.teachingMethod
COMMUNITY_TYPE = EX.communityType
THEME = EX.theme
ACTIVITY = EX.activity

OPTIONS = {
    "person_interests": ("人工智慧", "資料科學", "網路安全", "音樂", "攝影", "運動"),
    "person_expertise": ("人工智慧", "資料科學", "網路安全", "程式設計", "數學"),
    "course_fields": ("人工智慧", "資料科學", "網路安全", "程式設計", "數學", "音樂"),
    "course_methods": ("講授", "實作", "討論"),
    "community_themes": ("人工智慧", "資料科學", "網路安全", "音樂", "攝影", "運動"),
    "community_activities": ("研究", "工作坊", "讀書會", "交流活動"),
}

VOCABULARY_SEMANTICS = {
    "person": FOAF.Person,
    "course": AIISO.Course,
    "community": FOAF.Group,
    "interest": INTEREST,
    "membership": FOAF.member,
    "enrollment": ENROLLED_IN,
    "teaching": TEACHES_COURSE,
}
