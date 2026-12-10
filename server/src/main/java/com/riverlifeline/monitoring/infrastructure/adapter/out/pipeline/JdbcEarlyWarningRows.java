package com.riverlifeline.monitoring.infrastructure.adapter.out.pipeline;

import java.sql.Timestamp;
import java.time.LocalDate;
import java.util.Optional;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;

/** Reads the pipeline's {@code early_warning} table with plain SQL. */
public class JdbcEarlyWarningRows implements EarlyWarningRows {
    private final NamedParameterJdbcTemplate jdbc;

    public JdbcEarlyWarningRows(NamedParameterJdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    @Override
    public Optional<Stamp> latest(String areaId) {
        return jdbc
                .query("""
                        SELECT issued_at, created_at FROM early_warning
                        WHERE area_id = :area ORDER BY issued_at DESC LIMIT 1
                        """, new MapSqlParameterSource("area", areaId), (rs, i) -> {
                    Timestamp created = rs.getTimestamp("created_at");
                    return new Stamp(
                            rs.getDate("issued_at").toLocalDate(), created == null ? null : created.toInstant());
                })
                .stream()
                .findFirst();
    }

    @Override
    public Optional<String> report(String areaId, LocalDate issuedAt) {
        return jdbc
                .query(
                        "SELECT report FROM early_warning WHERE area_id = :area AND issued_at = :issuedAt",
                        new MapSqlParameterSource("area", areaId).addValue("issuedAt", issuedAt),
                        (rs, i) -> rs.getString("report"))
                .stream()
                .findFirst();
    }
}
