// timeline scroll animation
const workcontainers = document.querySelectorAll('.workcontainer');
const timeline = document.querySelector('.timeline');

const options = {
  threshold: 0.3
};

// Workcontainers animation
const observer = new IntersectionObserver((entries) => {
  entries.forEach(entry => {
    if (entry.isIntersecting) {
      entry.target.classList.add('show');  // scroll down
    } else {
      entry.target.classList.remove('show'); // scroll up
    }
  });
}, options);

workcontainers.forEach(container => observer.observe(container));

// Timeline line animation
const lineObserver = new IntersectionObserver((entries) => {
  entries.forEach(entry => {
    if (entry.isIntersecting) {
      timeline.classList.add('line-animate');  // scroll down
    } else {
      
    }
  });
}, { threshold: 0.3 });

lineObserver.observe(timeline);


// heading animation  scroll

const text = document.querySelectorAll('.label');
  text.forEach(label => {
    label.innerHTML = label.textContent.split('').map((char, i) => {
      if (char === ' ') return '&nbsp;'; // keep actual space
      return `<span style="transition-delay:${i * 25}ms">${char}</span>`;
    }).join('');
  });

  // contactform

const inputs = document.querySelectorAll(".input-field");
const toggle_btn = document.querySelectorAll(".toggle");
const main = document.querySelector("main");
const bullets = document.querySelectorAll(".bullets span");
const images = document.querySelectorAll(".image");

inputs.forEach((inp) => {
  inp.addEventListener("focus", () => {
    inp.classList.add("active");
  });
  inp.addEventListener("blur", () => {
    if (inp.value != "") return;
    inp.classList.remove("active");
  });
});

toggle_btn.forEach((btn) => {
  btn.addEventListener("click", () => {
    main.classList.toggle("sign-up-mode");
  });
});

function moveSlider() {
  let index = this.dataset.value;

  let currentImage = document.querySelector(`.img-${index}`);
  images.forEach((img) => img.classList.remove("show"));
  currentImage.classList.add("show");

  const textSlider = document.querySelector(".text-group");
  textSlider.style.transform = `translateY(${-(index - 1) * 2.2}rem)`;

  bullets.forEach((bull) => bull.classList.remove("active"));
  this.classList.add("active");
}

bullets.forEach((bullet) => {
  bullet.addEventListener("click", moveSlider);
});

// Select all navbar links
const links = document.querySelectorAll('.menu .link');

links.forEach(link => {
  link.addEventListener('click', () => {
    // Remove active class from all links
    links.forEach(l => l.classList.remove('active'));
    // Add active class to the clicked link
    link.classList.add('active');
  });
});
