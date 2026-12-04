const habitDesc = document.getElementById("habitDesc");
const habitTypeBtns = document.querySelectorAll(".habit-type");
const openCreateBtn = document.getElementById("openCreate");
const createForm = document.getElementById("createForm");
const habitInput = document.getElementById("customHabitInput");
const habitItems = document.querySelectorAll(".habit-item");

let selectedType = "regular";

const descriptions = {
    regular: "Build positive habits for your daily routine.",
    negative: "Reduce or quit habits that affect you negatively.",
    todo: "One-time tasks you want to complete."
};

habitTypeBtns.forEach(btn => {
    btn.addEventListener("click", () => {
        habitTypeBtns.forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        selectedType = btn.dataset.type || "regular";
        habitDesc.textContent = descriptions[selectedType];
    });
});

openCreateBtn.addEventListener("click", () => {
    createForm.classList.toggle("hidden");
    if (!createForm.classList.contains("hidden")) {
        habitInput.focus();
    }
});

async function saveHabitToDashboard(habitName) {
    const cleanName = habitName.trim();
    if (!cleanName) {
        alert("Please enter a habit name");
        return;
    }

    const response = await fetch("/add-habit", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            habit_name: cleanName,
            habit_type: selectedType,
            shift: "ALL"
        })
    });

    if (!response.ok) {
        alert("Could not save habit. Please try again.");
        return;
    }

    const data = await response.json();
    window.location.href = data.redirect || "/dashboard";
}

habitItems.forEach(item => {
    item.style.width = "100%";
    item.style.textAlign = "left";
    item.style.border = "none";
    item.style.fontSize = "16px";
    item.style.color = "#fff";

    item.addEventListener("click", () => {
        item.classList.add("selected");
        saveHabitToDashboard(item.textContent);
    });
});

createForm.addEventListener("submit", (e) => {
    e.preventDefault();
    saveHabitToDashboard(habitInput.value);
});