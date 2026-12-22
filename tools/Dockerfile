FROM rust:1.94.0-bookworm@sha256:365468470075493dc4583f47387001854321c5a8583ea9604b297e67f01c5a4f
RUN rustup target add x86_64-unknown-linux-musl aarch64-unknown-linux-musl \
    && ln -s "$(rustc --print sysroot)" /toolchain
ENV PATH="/toolchain/bin:${PATH}" HOME=/tmp CARGO_HOME=/tmp/cargo CARGO_TARGET_DIR=/tmp/target \
    CARGO_TARGET_X86_64_UNKNOWN_LINUX_MUSL_LINKER=rust-lld \
    CARGO_TARGET_AARCH64_UNKNOWN_LINUX_MUSL_LINKER=rust-lld
