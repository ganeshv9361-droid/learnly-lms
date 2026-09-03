import { useState, useEffect, useRef } from "react";
import { useAuth } from "../context/AuthContext";
import api from "../api/axios";
import AnimatedCounter from "../components/AnimatedCounter";
import PaymentModal from "../components/PaymentModal";
import MobileLayout from "../components/MobileLayout";
import AITutorChat from "../components/AITutorChat";
import Logo from "../components/Logo";
import LeaderboardTab from "../components/LeaderboardTab";
import NotesPanel from "../components/NotesPanel";
import StudentProfile from "../components/StudentProfile";

function getYoutubeId(url) {
  const match = url?.match(
    /(?:youtube\.com\/watch\?v=|youtu\.be\/)([^&\n?#]+)/,
  );
  return match ? match[1] : null;
}

const navItems = [
  ["ai-tutor", "🤖", "AI Tutor"],
  ["courses", "📚", "Courses"],
  ["my-courses", "📖", "My Courses"],
  ["wishlist", "❤️", "Wishlist"],
  ["leaderboard", "🏆", "Leaderboard"],
  ["announcements", "📢", "Announcements"],
  ["assignments", "📝", "Assignments"],
  ["quizzes", "🧪", "Quizzes"],
  ["attendance", "🕐", "Attendance"],
  ["certificates", "🏅", "Certificates"],
  ["orders", "💳", "Orders"],
  ["referral", "🔗", "Refer"],
  ["profile", "👤", "Profile"],
];

function UpcomingClasses() {
  const [classes, setClasses] = useState([]);
  useEffect(() => {
    api
      .get("/live-classes/upcoming")
      .then((r) => setClasses(r.data))
      .catch(() => {});
  }, []);
  if (classes.length === 0) return null;
  return (
    <div className="mb-6">
      <div className="text-sm font-bold text-white mb-3 flex items-center gap-2">
        <span>📹</span>
        <span>Upcoming Live Classes</span>
      </div>
      <div className="space-y-3">
        {classes.map((lc) => (
          <div
            key={lc.id}
            className="p-4 rounded-2xl bg-[#12162a]/80 border border-purple-500/20 backdrop-blur-xl flex items-center gap-4 shadow-lg"
          >
            <div className="w-11 h-11 rounded-xl bg-purple-500/10 border border-purple-500/20 flex items-center justify-center text-xl shrink-0">
              📹
            </div>
            <div className="flex-1 min-w-0">
              <div className="text-sm font-semibold text-white truncate">
                {lc.title}
              </div>
              <div className="text-xs text-gray-400 truncate mt-0.5">{lc.course}</div>
              <div className="text-xs text-purple-400 font-medium mt-1">
                {new Date(lc.scheduled_at).toLocaleDateString("en-IN", {
                  day: "numeric",
                  month: "short",
                  hour: "2-digit",
                  minute: "2-digit",
                })}{" "}
                · {lc.duration_mins} mins
              </div>
            </div>
            <a
              href={lc.meet_link}
              target="_blank"
              rel="noreferrer"
              className="px-4 py-2 rounded-xl text-xs font-semibold text-white bg-gradient-to-r from-purple-600 to-cyan-500 hover:brightness-110 transition shadow-md shadow-purple-600/20 shrink-0"
            >
              Join ↗
            </a>
          </div>
        ))}
      </div>
    </div>
  );
}

export default function StudentDashboard() {
  const { user, logout } = useAuth();
  const [tab, setTab] = useState("courses");
  const [courseTab, setCourseTab] = useState("videos");
  const [courses, setCourses] = useState([]);
  const [enrollments, setEnrollments] = useState([]);
  const [attendance, setAttendance] = useState(null);
  const [submissions, setSubmissions] = useState([]);
  const [attempts, setAttempts] = useState([]);
  const [certificates, setCertificates] = useState([]);
  const [referral, setReferral] = useState(null);
  const [announcements, setAnnouncements] = useState([]);
  const [orders, setOrders] = useState([]);
  const [msg, setMsg] = useState({ text: "", type: "success" });
  const [playingCourse, setPlayingCourse] = useState(null);
  const [videos, setVideos] = useState([]);
  const [activeVideo, setActiveVideo] = useState(null);
  const videoRef = useRef(null);
  const [videoSpeed, setVideoSpeed] = useState(1);
  const [assignments, setAssignments] = useState([]);
  const [submitForm, setSubmitForm] = useState({
    assignment_id: "",
    note: "",
    file: null,
  });
  const fileRef = useRef();
  const [quizzes, setQuizzes] = useState([]);
  const [activeQuiz, setActiveQuiz] = useState(null);
  const [questions, setQuestions] = useState([]);
  const [answers, setAnswers] = useState({});
  const [quizResult, setQuizResult] = useState(null);
  const [payingCourse, setPayingCourse] = useState(null);
  const [teacherContact, setTeacherContact] = useState(null);
  const [search, setSearch] = useState("");
  const [activeCategory, setActiveCategory] = useState("All");
  const categories = [
    "All",
    "Technology",
    "Programming",
    "Business",
    "Design",
    "Science",
    "Language",
    "Music",
    "Health",
    "General",
    "Other",
  ];
  const [streak, setStreak] = useState({
    current_streak: 0,
    longest_streak: 0,
    total_days: 0,
  });
  const [discussions, setDiscussions] = useState([]);
  const [discussionMsg, setDiscussionMsg] = useState("");
  const [replyTo, setReplyTo] = useState(null);
  const [ratings, setRatings] = useState({ average: 0, total: 0, ratings: [] });
  const [myRating, setMyRating] = useState({ rating: 0, review: "" });
  const [wishlist, setWishlist] = useState([]);
  const [wishlisted, setWishlisted] = useState({});
  const [previewVideo, setPreviewVideo] = useState(null);
  const [previewCourse, setPreviewCourse] = useState(null);
  const [courseThumbnails, setCourseThumbnails] = useState({});

  const flash = (text, type = "success") => {
    setMsg({ text, type });
    setTimeout(() => setMsg({ text: "", type: "success" }), 3500);
  };

  const loadAll = () => {
    api
      .get("/courses/all")
      .then((r) => setCourses(r.data))
      .catch(() => api.get("/courses/").then((r) => setCourses(r.data)));
    api.get("/enrollments/my").then((r) => setEnrollments(r.data));
    api.get("/attendance/my").then((r) => setAttendance(r.data));
    api.get("/assignments/my-submissions").then((r) => setSubmissions(r.data));
    api.get("/quizzes/my-attempts").then((r) => setAttempts(r.data));
    api.get("/certificates/my").then((r) => setCertificates(r.data));
    api.get("/referrals/my-code").then((r) => setReferral(r.data));
    api.get("/announcements/my").then((r) => setAnnouncements(r.data));
    api.get("/payments/my-orders").then((r) => setOrders(r.data));
    api
      .get("/streaks/my")
      .then((r) => setStreak(r.data))
      .catch(() => {});
    api
      .get("/wishlist/my")
      .then((r) => {
        setWishlist(r.data);
        const map = {};
        r.data.forEach((w) => {
          map[w.course_id] = true;
        });
        setWishlisted(map);
      })
      .catch(() => {});
  };

  useEffect(() => {
    loadAll();
  }, []);

  useEffect(() => {
    if (courses.length === 0) return;
    courses.forEach(async (c) => {
      try {
        const r = await api.get(`/videos/course/${c.id}`);
        const firstYT = r.data.find((v) => v.youtube_url);
        if (firstYT) {
          const match = firstYT.youtube_url.match(
            /(?:youtube\.com\/watch\?v=|youtu\.be\/)([^&\n?#]+)/,
          );
          if (match) {
            setCourseThumbnails((prev) => ({
              ...prev,
              [c.id]: `https://img.youtube.com/vi/${match[1]}/hqdefault.jpg`,
            }));
          }
        }
      } catch (e) {}
    });
  }, [courses]);

  const toggleWishlist = async (courseId, e) => {
    e.stopPropagation();
    try {
      const r = await api.post("/wishlist/add", { course_id: courseId });
      setWishlisted((w) => ({ ...w, [courseId]: r.data.wishlisted }));
      if (r.data.wishlisted) {
        flash("Added to wishlist ❤️");
      } else {
        flash("Removed from wishlist");
        setWishlist((w) => w.filter((x) => x.course_id !== courseId));
      }
    } catch (e) {}
  };

  const openPreview = async (course, e) => {
    e.stopPropagation();
    try {
      const r = await api.get(`/videos/preview/${course.id}`);
      setPreviewVideo(r.data);
      setPreviewCourse(course);
    } catch (e) {
      flash("No preview available", "error");
    }
  };

  const enroll = async (course_id) => {
    try {
      await api.post("/enrollments/", { course_id });
      loadAll();
      flash("Enrolled successfully! 🎉");
    } catch (e) {
      flash(e.response?.data?.detail || "Error", "error");
    }
  };

  const openCourse = async (enrollment) => {
    try {
      setPlayingCourse(enrollment);
      setActiveVideo(null);
      setQuizResult(null);
      setActiveQuiz(null);
      setCourseTab("videos");
      setTeacherContact(null);

      api.post("/streaks/study").catch(() => {});

      const [vids, asgn, qzs, contact, disc, rat, myRat] = await Promise.all([
        api.get(`/videos/course/${enrollment.course_id}`),
        api.get(`/assignments/course/${enrollment.course_id}`),
        api.get(`/quizzes/course/${enrollment.course_id}`),
        api.get(`/teacher-profile/course/${enrollment.course_id}/teacher-contact`).catch(() => ({ data: null })),
        api.get(`/discussions/course/${enrollment.course_id}`).catch(() => ({ data: [] })),
        api.get(`/ratings/course/${enrollment.course_id}`).catch(() => ({ data: [] })),
        api.get(`/ratings/my/${enrollment.course_id}`).catch(() => ({ data: null })),
      ]);

      setVideos(vids.data);
      setAssignments(asgn.data);
      setQuizzes(qzs.data);
      setTeacherContact(contact.data);
      setDiscussions(disc.data);
      setRatings(rat.data);
      setMyRating(myRat.data);

      if (vids.data && vids.data.length > 0) {
        setActiveVideo(vids.data[0]);
      }
    } catch (e) {
      flash(e.response?.data?.detail || "Failed to load course", "error");
    }
  };

  const markVideoWatched = async (video) => {
    try {
      await api.post("/watch/mark-watched", {
        video_id: video.id,
        course_id: playingCourse.course_id,
      });
      loadAll();
    } catch (e) {}
  };

  const submitAssignment = async (e) => {
    e.preventDefault();
    if (!submitForm.file) return;

    const fd = new FormData();
    fd.append("assignment_id", submitForm.assignment_id);
    fd.append("note", submitForm.note);
    fd.append("file", submitForm.file);

    try {
      await api.post("/assignments/submit", fd, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setSubmitForm({ assignment_id: "", note: "", file: null });
      if (fileRef.current) fileRef.current.value = "";
      loadAll();
      flash("Assignment submitted! 📝");
    } catch (e) {
      flash(e.response?.data?.detail || "Error", "error");
    }
  };

  const startQuiz = async (quiz) => {
    try {
      const r = await api.get(`/quizzes/${quiz.id}/questions`);
      setActiveQuiz(quiz);
      setQuestions(r.data);
      setAnswers({});
      setQuizResult(null);
    } catch (e) {
      flash(e.response?.data?.detail || "Already attempted", "error");
    }
  };

  const submitQuiz = async () => {
    const ans = Object.entries(answers).map(([question_id, answer]) => ({
      question_id: parseInt(question_id),
      answer,
    }));

    try {
      const r = await api.post("/quizzes/attempt", {
        quiz_id: activeQuiz.id,
        answers: ans,
      });
      setQuizResult(r.data);
      setActiveQuiz(null);
      loadAll();
    } catch (e) {
      flash(e.response?.data?.detail || "Error", "error");
    }
  };

  const downloadCert = (cert) => {
    const verifyUrl = `https://learnly-lms-hqch.onrender.com/api/verify-cert/${cert.id}`;
    const qrUrl = `https://api.qrserver.com/v1/create-qr-code/?size=120x120&data=${encodeURIComponent(verifyUrl)}`;
    const html = `<!DOCTYPE html><html>...</html>`; // Standard certificate template
    const blob = new Blob([html], { type: "text/html" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${cert.course.replace(/\s+/g, "-")}-certificate.html`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const copyReferral = () => {
    navigator.clipboard.writeText(referral?.referral_link || "");
    flash("Referral link copied! 🔗");
  };

  const sidebarContent = ({ closeSidebar, collapsed }) => (
    <div className="flex flex-col h-full bg-[#0a0d1a]/90 border-r border-white/10">
      <div className="p-5 border-b border-white/10 shrink-0">
        {collapsed ? (
          <div className="flex justify-center"><Logo size={32} showText={false} /></div>
        ) : (
          <Logo size={32} textSize="text-lg" />
        )}
      </div>
      <nav className="flex-1 p-3 space-y-1 overflow-y-auto">
        {navItems.map(([key, icon, label]) => (
          <button
            key={key}
            onClick={() => { setTab(key); closeSidebar(); }}
            className={`w-full flex items-center px-3.5 py-3 rounded-xl text-sm font-medium transition-all ${
              tab === key
                ? "bg-gradient-to-r from-purple-600/30 to-cyan-500/20 text-white border border-purple-500/30 shadow-lg shadow-purple-600/10"
                : "text-gray-400 hover:text-white hover:bg-white/5"
            } ${collapsed ? "justify-center" : ""}`}
            title={collapsed ? label : ""}
          >
            <span className="text-lg shrink-0">{icon}</span>
            {!collapsed && <span className="ml-3 truncate">{label}</span>}
          </button>
        ))}
      </nav>
      <div className="p-4 border-t border-white/10">
        {!collapsed && (
          <div className="flex items-center gap-3 p-3 rounded-xl bg-white/5 border border-white/5 mb-3">
            <div className="w-9 h-9 rounded-full bg-gradient-to-tr from-purple-600 to-cyan-500 flex items-center justify-center text-xs font-bold text-white shrink-0">
              {user?.name?.[0]?.toUpperCase()}
            </div>
            <div className="flex-1 min-w-0">
              <div className="text-xs font-semibold text-white truncate">{user?.name}</div>
              <div className="text-[11px] text-purple-400 font-medium">Student</div>
            </div>
          </div>
        )}
        <button
          onClick={logout}
          className={`w-full flex items-center px-3 py-2.5 rounded-xl text-xs font-semibold text-red-400 hover:bg-red-500/10 transition ${
            collapsed ? "justify-center" : "gap-2"
          }`}
        >
          <span>⏻</span>
          {!collapsed && "Sign out"}
        </button>
      </div>
    </div>
  );

  return (
    <>
      {payingCourse && (
        <PaymentModal
          course={payingCourse}
          onClose={() => setPayingCourse(null)}
          onSuccess={() => { setPayingCourse(null); loadAll(); flash("Payment successful! 🎉"); }}
        />
      )}

      <MobileLayout
        sidebar={sidebarContent}
        topbarTitle={tab.replace(/-/g, " ").replace(/\b\w/g, (l) => l.toUpperCase())}
        topbarSub={`Welcome back, ${user?.name?.split(" ")[0]} 👋`}
        bottomNavItems={navItems}
        activeTab={tab}
        onTabChange={setTab}
      >
        {msg.text && (
          <div className={`mx-6 mt-4 text-sm px-4 py-3 rounded-xl border flex items-center gap-2 ${
            msg.type === "error" ? "bg-red-500/10 border-red-500/20 text-red-400" : "bg-emerald-500/10 border-emerald-500/20 text-emerald-400"
          }`}>
            <span>{msg.type === "error" ? "⚠️" : "✨"}</span>
            <span>{msg.text}</span>
          </div>
        )}

        <div className="p-4 sm:p-6 lg:p-8 max-w-7xl mx-auto">
          {/* Top Modern Stats Row */}
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3.5 mb-8">
            {[
              ["📚", enrollments.length, "", "Enrolled", "from-purple-500/15 to-blue-500/15", "text-purple-400"],
              ["⏰", attendance?.rate || 0, "%", "Attendance", "from-emerald-500/15 to-teal-500/15", "text-emerald-400"],
              ["🧪", attempts.length, "", "Quizzes", "from-amber-500/15 to-orange-500/15", "text-amber-400"],
              ["🏅", certificates.length, "", "Certs", "from-cyan-500/15 to-blue-500/15", "text-cyan-400"],
              ["🔥", streak.current_streak, "🔥", "Streak", "from-rose-500/15 to-orange-500/15", "text-rose-400"],
            ].map(([icon, value, suffix, label, gradient, textColor]) => (
              <div
                key={label}
                className={`relative overflow-hidden p-4 rounded-2xl bg-gradient-to-br ${gradient} border border-white/10 backdrop-blur-xl flex items-center gap-3.5 shadow-xl shadow-black/30 transition hover:border-white/20`}
              >
                <div className="text-2xl sm:text-3xl p-2.5 rounded-xl bg-white/5 border border-white/10 shrink-0">
                  {icon}
                </div>
                <div>
                  <div className={`text-xl sm:text-2xl font-extrabold ${textColor}`}>
                    <AnimatedCounter value={value} suffix={suffix} />
                  </div>
                  <div className="text-[10px] font-bold text-gray-400 uppercase tracking-wider mt-0.5">{label}</div>
                </div>
              </div>
            ))}
          </div>

          {tab === "courses" && (
            <div className="animate-fade-up">
              {/* Search bar & Categories */}
              <div className="flex flex-col sm:flex-row gap-3 mb-6">
                <div className="relative flex-1">
                  <span className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-400">🔍</span>
                  <input
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                    placeholder="Search courses by title or instructor..."
                    className="w-full bg-[#12162a]/80 border border-white/10 rounded-2xl py-3.5 pl-11 pr-10 text-sm text-white placeholder-gray-500 focus:outline-none focus:border-purple-500 focus:ring-2 focus:ring-purple-500/20 backdrop-blur-xl transition shadow-inner"
                  />
                  {search && (
                    <button onClick={() => setSearch("")} className="absolute right-3.5 top-1/2 -translate-y-1/2 text-gray-400 hover:text-white">✕</button>
                  )}
                </div>
              </div>

              {/* Smooth Category Pills */}
              <div className="flex gap-2 overflow-x-auto pb-4 mb-6 scrollbar-none">
                {categories.map((cat) => (
                  <button
                    key={cat}
                    onClick={() => setActiveCategory(cat)}
                    className={`shrink-0 px-4 py-2 rounded-xl text-xs font-semibold transition-all shadow-sm ${
                      activeCategory === cat
                        ? "bg-gradient-to-r from-purple-600 to-cyan-500 text-white shadow-purple-600/25 border border-purple-400/30"
                        : "bg-white/5 text-gray-400 border border-white/10 hover:bg-white/10 hover:text-white"
                    }`}
                  >
                    {cat}
                  </button>
                ))}
              </div>

              {/* Course Grid */}
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
                {courses
                  .filter((c) => {
                    const matchSearch = !search || c.title.toLowerCase().includes(search.toLowerCase()) || c.instructor?.toLowerCase().includes(search.toLowerCase());
                    const matchCat = activeCategory === "All" || c.category === activeCategory;
                    return matchSearch && matchCat;
                  })
                  .map((c) => {
                    const enrolled = enrollments.find((e) => e.course_id === c.id);
                    return (
                      <div
                        key={c.id}
                        className="group bg-[#13172c]/80 border border-white/10 rounded-2xl overflow-hidden hover:border-purple-500/40 transition-all duration-300 shadow-xl backdrop-blur-xl flex flex-col justify-between"
                      >
                        <div>
                          <div className="relative h-44 overflow-hidden bg-black/40">
                            {courseThumbnails[c.id] ? (
                              <img src={courseThumbnails[c.id]} alt={c.title} className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500" />
                            ) : (
                              <div className="w-full h-full flex items-center justify-center bg-gradient-to-br from-purple-600/20 to-cyan-500/20 text-3xl">
                                {c.is_paid ? "💎" : "🎓"}
                              </div>
                            )}
                            <div className="absolute inset-0 bg-gradient-to-t from-[#13172c] via-transparent to-transparent opacity-80" />
                            
                            <div className="absolute top-3 right-3 flex gap-2">
                              {c.is_paid ? (
                                <span className="px-2.5 py-1 rounded-full text-[10px] font-bold bg-amber-500/20 border border-amber-500/30 text-amber-300 backdrop-blur-md">
                                  ₹{c.price}
                                </span>
                              ) : (
                                <span className="px-2.5 py-1 rounded-full text-[10px] font-bold bg-emerald-500/20 border border-emerald-500/30 text-emerald-300 backdrop-blur-md">
                                  FREE
                                </span>
                              )}
                            </div>

                            <button
                              onClick={(e) => toggleWishlist(c.id, e)}
                              className="absolute top-3 left-3 w-8 h-8 rounded-full bg-black/50 border border-white/10 flex items-center justify-center text-sm backdrop-blur-md hover:bg-black/70 transition"
                            >
                              {wishlisted[c.id] ? "❤️" : "🤍"}
                            </button>
                          </div>

                          <div className="p-5">
                            <h3 className="text-white font-bold text-base line-clamp-1 group-hover:text-purple-300 transition-colors">
                              {c.title}
                            </h3>
                            <p className="text-xs text-gray-400 mt-1">{c.instructor}</p>

                            <div className="flex items-center justify-between mt-4 text-xs">
                              <div className="flex items-center text-amber-400 font-semibold gap-1">
                                <span>★</span>
                                <span className="text-white">{c.avg_rating || "4.5"}</span>
                                <span className="text-gray-500">({c.total_ratings || 0})</span>
                              </div>
                              <div className="text-gray-400 bg-white/5 px-2.5 py-1 rounded-lg border border-white/5">
                                📦 {c.total_modules || 5} modules
                              </div>
                            </div>
                          </div>
                        </div>

                        <div className="p-5 pt-0">
                          {enrolled ? (
                            <div>
                              <div className="w-full bg-white/10 h-1.5 rounded-full overflow-hidden mb-3">
                                <div className="bg-gradient-to-r from-purple-500 to-cyan-400 h-full rounded-full" style={{ width: `${enrolled.progress}%` }} />
                              </div>
                              <button
                                onClick={() => openCourse(enrolled)}
                                className="w-full py-2.5 px-4 rounded-xl font-semibold text-xs text-white bg-gradient-to-r from-purple-600 to-cyan-500 hover:brightness-110 shadow-md shadow-purple-600/20 transition flex items-center justify-center gap-2"
                              >
                                <span>Continue Learning</span>
                                <span>→</span>
                              </button>
                            </div>
                          ) : c.is_paid ? (
                            <button
                              onClick={() => setPayingCourse(c)}
                              className="w-full py-2.5 px-4 rounded-xl font-semibold text-xs text-white bg-gradient-to-r from-amber-600 to-orange-500 hover:brightness-110 shadow-md shadow-amber-600/20 transition flex items-center justify-center gap-2"
                            >
                              <span>Buy Course · ₹{c.price}</span>
                              <span>→</span>
                            </button>
                          ) : (
                            <button
                              onClick={() => enroll(c.id)}
                              className="w-full py-2.5 px-4 rounded-xl font-semibold text-xs text-white bg-gradient-to-r from-purple-600 to-cyan-500 hover:brightness-110 shadow-md shadow-purple-600/20 transition flex items-center justify-center gap-2"
                            >
                              <span>Enroll Free</span>
                              <span>→</span>
                            </button>
                          )}
                        </div>
                      </div>
                    );
                  })}
              </div>
            </div>
          )}

          {tab === "my-courses" && (
            <div className="animate-fade-up space-y-4">
              <h2 className="text-xl font-bold text-white mb-4">My Enrolled Courses</h2>
              <UpcomingClasses />
              {enrollments.length === 0 ? (
                <div className="glass rounded-2xl p-12 text-center">
                  <div className="text-4xl mb-3">📖</div>
                  <div className="text-gray-400 text-sm mb-4">You haven't enrolled in any courses yet.</div>
                  <button onClick={() => setTab("courses")} className="btn-primary text-white px-6 py-2.5 rounded-xl text-sm font-semibold">
                    Browse Courses →
                  </button>
                </div>
              ) : (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  {enrollments.map((e) => (
                    <div key={e.enrollment_id} className="p-5 rounded-2xl bg-[#13172c]/80 border border-white/10 backdrop-blur-xl flex flex-col justify-between shadow-xl">
                      <div>
                        <div className="flex items-center gap-3.5 mb-3">
                          <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-purple-600/20 to-cyan-500/20 border border-purple-500/30 flex items-center justify-center text-xl shrink-0">
                            🎓
                          </div>
                          <div className="flex-1 min-w-0">
                            <h4 className="font-bold text-white text-base truncate">{e.course_title}</h4>
                            <p className="text-xs text-gray-400 truncate mt-0.5">{e.instructor}</p>
                          </div>
                        </div>
                        <div className="flex items-center justify-between text-xs text-gray-400 mb-1.5 font-medium">
                          <span>Progress</span>
                          <span className="text-purple-400 font-bold">{e.progress}%</span>
                        </div>
                        <div className="w-full bg-white/10 h-2 rounded-full overflow-hidden mb-4">
                          <div className="bg-gradient-to-r from-purple-500 to-cyan-400 h-full rounded-full transition-all duration-500" style={{ width: `${e.progress}%` }} />
                        </div>
                      </div>
                      <button onClick={() => openCourse(e)} className="w-full py-2.5 rounded-xl font-semibold text-xs text-white bg-gradient-to-r from-purple-600 to-cyan-500 hover:brightness-110 shadow-md shadow-purple-600/20 transition">
                        Continue Learning →
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {tab === "profile" && <StudentProfile user={user} />}
          {tab === "ai-tutor" && (
            <div className="h-[calc(100vh-180px)] max-w-3xl mx-auto rounded-2xl bg-[#12162a]/90 border border-white/10 overflow-hidden flex flex-col shadow-2xl backdrop-blur-xl">
              <div className="p-4 border-b border-white/10 flex items-center gap-3 bg-white/5">
                <div className="w-10 h-10 rounded-xl bg-purple-600/20 border border-purple-500/30 flex items-center justify-center text-lg">🤖</div>
                <div>
                  <h3 className="text-white font-bold text-sm">AI Tutor Assistant</h3>
                  <p className="text-[11px] text-gray-400">Powered by Gemini · Ask anything about your courses</p>
                </div>
              </div>
              <div className="flex-1 min-h-0"><AITutorChat /></div>
            </div>
          )}
          {tab === "leaderboard" && <LeaderboardTab />}
          {tab === "certificates" && (
            <div className="animate-fade-up">
              <h2 className="text-xl font-bold text-white mb-6">🏅 My Earned Certificates</h2>
              {certificates.length === 0 ? (
                <div className="glass rounded-2xl p-12 text-center">
                  <div className="text-5xl mb-3">📜</div>
                  <div className="text-gray-300 font-semibold mb-1">No certificates earned yet</div>
                  <p className="text-xs text-gray-500">Complete all modules of a course to unlock your certificate.</p>
                </div>
              ) : (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
                  {certificates.map((c) => (
                    <div key={c.id} className="p-6 rounded-2xl bg-gradient-to-br from-[#13131f] to-[#1a1030] border border-purple-500/30 relative shadow-2xl">
                      <div className="flex justify-between items-start mb-4">
                        <div className="flex items-center gap-2">
                          <span className="text-xl">✦</span>
                          <span className="text-xs font-bold tracking-widest text-purple-300 uppercase">Learnly Verified</span>
                        </div>
                        <span className="px-2.5 py-1 rounded-full text-[10px] font-bold bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">Verified</span>
                      </div>
                      <h3 className="text-xl font-bold text-white mb-1">{c.course}</h3>
                      <p className="text-xs text-gray-400 mb-6">Awarded to {user?.name}</p>
                      <button onClick={() => downloadCert(c)} className="w-full py-2.5 rounded-xl font-semibold text-xs text-white bg-gradient-to-r from-purple-600 to-cyan-500 hover:brightness-110 shadow-md shadow-purple-600/20 transition">
                        Download Certificate ⬇
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </MobileLayout>
    </>
  );
}