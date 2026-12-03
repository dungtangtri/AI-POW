package com.finhealth.airbac.repository;

import com.finhealth.airbac.entity.AccessAuditLogEntity;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface AccessAuditLogRepository extends JpaRepository<AccessAuditLogEntity, Long> {
    List<AccessAuditLogEntity> findByIsHistoricalSeedFalseOrderByEventTimeDescIdDesc();
    List<AccessAuditLogEntity> findByIsHistoricalSeedTrue();
    List<AccessAuditLogEntity> findAllByOrderByEventTimeDescIdDesc();
}
