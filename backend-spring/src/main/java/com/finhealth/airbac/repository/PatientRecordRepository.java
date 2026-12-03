package com.finhealth.airbac.repository;

import com.finhealth.airbac.entity.PatientRecordEntity;
import org.springframework.data.jpa.repository.JpaRepository;

public interface PatientRecordRepository extends JpaRepository<PatientRecordEntity, Long> {
}
