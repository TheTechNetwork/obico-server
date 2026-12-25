document.addEventListener('DOMContentLoaded', function () {
    var tosCheckbox = document.querySelector('input#tos-checkbox');
    if (tosCheckbox) {
        tosCheckbox.addEventListener('change', function () {
            document.querySelectorAll('a.btn, button.btn').forEach(function (button) {
                button.classList.toggle('disabled', !tosCheckbox.checked);
                if (button.tagName === 'BUTTON') button.disabled = !tosCheckbox.checked;
            });
        });
    }

    // Prevent double submission
    var form = document.getElementById('signup_form');
    form.addEventListener('submit', function () {
        var submitButton = form.querySelector('button[type="submit"]');
        submitButton.disabled = true;
        submitButton.classList.add('disabled');

        setTimeout(function () {
            submitButton.disabled = false;
            submitButton.classList.remove('disabled');
        }, 3000);
    });
});
