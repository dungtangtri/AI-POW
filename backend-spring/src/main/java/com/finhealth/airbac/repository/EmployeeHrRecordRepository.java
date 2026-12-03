package com.finhealth.airbac.repository;

import com.finhealth.airbac.entity.EmployeeHrRecordEntity;
import org.springframework.data.jpa.repository.JpaRepository;

public interface EmployeeHrRecordRepository extends JpaRepository<EmployeeHrRecordEntity, Long> {
}
