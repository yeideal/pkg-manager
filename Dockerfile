FROM eclipse-temurin:17-jre-jammy
LABEL org.opencontainers.image.source="https://github.com/yeideal/pkg-manager" org.opencontainers.image.title="Pkg Manager"
WORKDIR /app
COPY --chown=10001:10001 --chmod=0444 pkg-manager.jar /app/app.jar
COPY --chmod=0444 THIRD_PARTY_FRONTEND.txt /app/THIRD_PARTY_FRONTEND.txt
USER 10001:10001
ENV PORT=8080 PKG_STORAGE=/app/data/packages MINIO_CONFIG=/app/config/key.conf
EXPOSE 8080
ENTRYPOINT ["java","-XX:MaxRAMPercentage=75","-jar","/app/app.jar"]
