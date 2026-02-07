# 1. Use Python 3.12 (Amazon Linux 2023)
FROM public.ecr.aws/lambda/python:3.12

# 2. Install Linux System Dependencies
RUN dnf install -y \
    alsa-lib at-spi2-atk at-spi2-core atk cups-libs \
    dbus-glib dbus-libs gtk3 libXcomposite libXcursor \
    libXdamage libXext libXi libXrandr libXScrnSaver \
    libXtst pango xorg-x11-fonts-100dpi xorg-x11-fonts-75dpi \
    xorg-x11-fonts-cyrillic xorg-x11-fonts-misc \
    xorg-x11-fonts-Type1 xorg-x11-utils \
    && dnf clean all

# 3. Define where Playwright installs browsers
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright

# 4. Copy Dependencies Manifest
COPY requirements.txt ${LAMBDA_TASK_ROOT}

# 5. Install Python Libs & Playwright Browser
RUN pip install -r requirements.txt
RUN playwright install chromium

# 6. Copy Source Code
COPY src/ ${LAMBDA_TASK_ROOT}/src/
COPY main.py ${LAMBDA_TASK_ROOT}

# 7. Set the Entry Point
CMD [ "main.lambda_handler" ]